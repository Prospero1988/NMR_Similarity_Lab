"""Scientific reports use the same publication renderer as figure export."""
from pathlib import Path
from dataclasses import asdict
import base64,csv,html,io,json,re
import numpy as np
from . import __version__
from .figures import render,render_summary,figure_bytes,FigureOptions
from .storage import save_configuration

def current(project,result):
    if result is None or result.fingerprint!=project.fingerprint():raise ValueError('Analysis is stale. Recalculate before exporting.')

def scalar(value):
    if value is None:return 'undefined'
    if isinstance(value,(float,np.floating)):return f'{value:.10g}' if np.isfinite(value) else 'undefined'
    if isinstance(value,(dict,list,tuple)):return json.dumps(value,ensure_ascii=False)
    return str(value)

def acquisition_rows(project):
    keys=['recvr_gain','scans','total_scans','x_acq_duration','x_sweep','x_sweep_clipped','x_points','x_points_input','x_freq','temp_get','relaxation_delay','irr_mode','irr_offset','x_pulse','digital_filter','digital_filter_status','clipped','filter_factor']
    # Include every available acquisition parameter; requested comparison fields appear first.
    keys+=sorted(set().union(*(s.metadata.get('parameters',{}) for s in project.spectra))-set(keys))
    rows=[]
    for key in keys:
        vals=[s.metadata.get('parameters',{}).get(key) for s in project.spectra]
        texts=[scalar(v['value']) if v is not None else 'not recorded' for v in vals]
        rows.append(dict(parameter=key,values=texts,different=len(set(texts))>1,raw=vals))
    return rows

def table_rows(result,kind=None):
    keys=['mode','region','kind','x_label','y_label','n','pearson','cosine','rmse','mad','mad_pct','denominator','scope','normalization','alignment','undefined']
    return keys,[[r.get(k) for k in keys] for r in result.rows if kind is None or r['kind']==kind]

def safe_cell(v):
    text=scalar(v)
    return "'"+text if text.startswith(('=','+','-','@')) else text

def export_csv(path,project,result):
    current(project,result);keys,rows=table_rows(result)
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(keys);w.writerows([[safe_cell(v) if not isinstance(v,(int,float)) else v for v in row] for row in rows])

def export_xlsx(path,project,result):
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill,Alignment
    current(project,result);wb=Workbook();wb.remove(wb.active)
    datasets={'Metrics':table_rows(result)}
    for title,records in [('Interpolation',result.interpolation),('Transformations',result.transformations),('Error contributions',result.attribution),('Quality control',result.qc)]:
        keys=list(dict.fromkeys(k for row in records for k in row));datasets[title]=(keys,[[r.get(k) for k in keys] for r in records])
    datasets['Within-group summaries']=(['mode','region','group','n_preparations','pairs','pearson','cosine','rmse','mad','mad_pct'],[[r.get(k) for k in ['mode','region','group','n_preparations','pairs','pearson','cosine','rmse','mad','mad_pct']] for r in result.summaries])
    datasets['Acquisition']=(['Parameter']+[s.name for s in project.spectra],[[r['parameter']]+r['values'] for r in acquisition_rows(project)])
    for title,(keys,rows) in datasets.items():
        ws=wb.create_sheet(title);ws.append(keys)
        for row in rows:ws.append([v if isinstance(v,(float,int)) and not isinstance(v,bool) else safe_cell(v) for v in row])
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for c in ws[1]:c.font=Font(color='FFFFFF',bold=True);c.fill=PatternFill('solid',fgColor='183E5B');c.alignment=Alignment(wrap_text=True)
        for column in ws.columns:ws.column_dimensions[column[0].column_letter].width=min(45,max(14,max(len(str(c.value or '')) for c in list(column)[:40])+2))
    wb.save(path)

def export_spectra_csv(path,project,result,mode,region):
    current(project,result);data=result.modes[mode]['regions'][region];mask=data['mask'];keys=list(data['values'])
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['ppm','analytical_segment']+[safe_cell(result.labels[k]) for k in keys])
        for i in np.flatnonzero(mask):w.writerow([result.grid[i],int(data['segments'][i])]+[data['values'][k][i] for k in keys])

def report_content(project,result):
    current(project,result)
    sections=[]
    def prose(title,text):sections.append(dict(kind='prose',title=title,text=text))
    def table(title,headers,rows):sections.append(dict(kind='table',title=title,headers=headers,rows=rows))
    prose('Scope and interpretation',project.objective+' This report documents diagnostic spectral comparisons. High numerical similarity does not establish identity, equivalence or regulatory acceptance. Within-group variation is descriptive and is not a validated acceptance interval.')
    prose('Methods',f'NMR Similarity Lab {__version__}; analysis {result.at}. Reference: {result.labels[result.reference]}. The designated reference grid is restricted to intersecting supported chemical shift coverage; linear interpolation is not alignment. No extrapolation is used. Technical acquisitions are averaged within preparations; independent preparations receive equal weight in group means. Normalization is performed at the {project.settings["transform_level"]} level before rigid alignment. Group-level transformations are diagnostic and do not transform individual preparation results. Modes A, B, C and D retain their separate identities. Instrumental receiver gain correction is unvalidated and was not applied. The actual settings and source identifiers are included below.')
    table('Sample assignments',['Spectrum','Group','Preparation','Independent confirmed','Included'],[[s.name,next(g.name for g in project.groups if g.id==s.group_id),s.preparation,s.preparation_confirmed,s.include] for s in project.spectra])
    table('Group definitions',['Group','Condition','Concentration','Product','Batch'],[[g.name,g.condition,g.concentration,g.product,g.batch] for g in project.groups])
    important=['recvr_gain','scans','x_acq_duration','x_sweep','x_sweep_clipped','x_points','x_freq','temp_get','relaxation_delay','irr_mode','digital_filter','experiment']
    table('Acquisition metadata',['Parameter']+[s.name for s in project.spectra],[[r['parameter']]+r['values'] for r in acquisition_rows(project) if r['parameter'] in important or r['parameter'].startswith('wgh_')])
    table('Processing parameters',['Spectrum','LB Hz','FFT size','PH0 degrees','PH1 degrees per SW','Reference shift ppm','Baseline','Degree','Filter delay samples'],[[s.name,s.options['lb_Hz'],s.diagnostics['nfft'],s.options['phase0_deg'],s.options['phase1_deg'],s.options['ppm_shift'],s.options['baseline_enabled'],s.options['baseline_degree'],s.options['filter_delay_samples']] for s in project.spectra])
    table('Regions',['ROI','Low ppm','High ppm','Kind','Enabled'],[[r.name,r.low,r.high,r.kind,r.enabled] for r in project.rois])
    table('Analysis configuration',['Setting','Value'],[[k,v] for k,v in project.settings.items()])
    table('Baseline masks and referencing',['Spectrum','Baseline masks ppm','Solvent tail enabled','Solvent centre ppm','Referencing confirmed'],[[s.name,s.options.get('baseline_regions',[]),s.options.get('baseline_solvent_tail',False),s.options.get('solvent_center_ppm'),s.metadata.get('referencing_confirmed',False)] for s in project.spectra])
    prose('Metric and denominator definitions','Signed residuals are comparison minus reference. Pearson is the centered vector correlation; cosine is the normalized dot product. RMSE is sqrt(mean(residual²)); MAD is mean(abs(residual)). MAD percent is 100 × MAD / A_ref. A_ref is the original designated reference maximum minus minimum on the same supported region and is fixed across all pairs and modes. Denominator policy: '+project.settings['denominator_policy']+'. Combined regions use the union of included points once, equivalent to concatenating disjoint regions, with point-count weighting; regional metric averages are not substituted. Undefined metrics retain explicit reasons. Adjacent spectral points are not independent experimental observations.')
    prose('Analytical transformations','Mode A: original processed intensities, no analytical normalization or alignment. B: selected normalization only. C: selected alignment only. D: normalization then alignment. Normalization method: '+project.settings['normalization']+'. Alignment method: '+project.settings['alignment']+f'; maximum shift {project.settings["max_shift_ppm"]} ppm. Positive shift means a value added to the comparison chemical shift coordinates. Each local ROI is a separate rigid analytical segment and is not stitched into a physical spectrum. The normalization fitting regions and exclusions are recorded in the configuration. Least-squares scaling uses dot(reference,comparison)/dot(comparison,comparison), with no intercept. TSP normalization requires analyst confirmation of suitability. No best-mode preference or physical-cause attribution is inferred.')
    table('Transformation factors and shifts',['Mode','Entity','Region','Method','Factor','Shift ppm','Residual RMSE'],[[r.get(k) for k in ('mode','label','region','method','factor','shift_ppm','residual_rmse')] for r in result.transformations])
    table('Interpolation validation',['Spectrum','Region','Points','Round-trip RMSE','Maximum absolute error'],[[r[k] for k in ('spectrum','region','n','rmse','max_abs')] for r in result.interpolation])
    for kind,title in [('group_mean','Between-group mean spectrum results'),('within_preparation','Within-group preparation pairs')]:
        table(title,['Mode','Region','Reference','Comparison','Points','Pearson','Cosine','RMSE','MAD','MAD percent','A ref'],[[r[k] for k in ('mode','region','x_label','y_label','n','pearson','cosine','rmse','mad','mad_pct','denominator')] for r in result.rows if r['kind']==kind])
    table('Within-group descriptive summaries',['Mode','Region','Group','Preparations','Pairs','RMSE mean','RMSE SD','MAD mean','Pearson min','Pearson max'],[[r['mode'],r['region'],r['group'],r['n_preparations'],r['pairs'],r['rmse']['mean'],r['rmse']['sd'],r['mad']['mean'],r['pearson']['minimum'],r['pearson']['maximum']] for r in result.summaries])
    table('Quality control',['Severity','Code','Finding'],[[r[k] for k in ('severity','code','message')] for r in result.qc])
    table('Regional error contributions',['Mode','Evaluated region','Component','Reference','Comparison','Squared error percent','Absolute difference percent'],[[r[k] for k in ('mode','region','component','x_label','y_label','sse_percent','sae_percent')] for r in result.attribution if r['region'] in project.combined])
    table('Source traceability',['Spectrum','Source SHA256','Source file'],[[s.name,s.metadata.get('source_sha256'),s.metadata.get('source_path')] for s in project.spectra])
    for mode,value in result.modes.items():
        if 'error' in value:
            prose('Unavailable mode '+mode,value['error']);continue
        for region,data in value['regions'].items():
            # A and D individual/variability views complement four-panel A–D figures.
            kinds=('individual_overlay','variability') if mode=='A' else ('variability',) if mode=='D' else ()
            for kind in kinds:
                if len([k for k in data['values'] if k.startswith('group:')])<2 and kind=='difference':continue
                options=FigureOptions(width_mm=170,height_mm=80,font_size=8)
                fig=render(result,mode,region,kind,options)
                names=', '.join(result.labels[k] for k in data['values'] if k.startswith('group:'))
                caption=f'{kind.replace("_"," ").capitalize()} for {names}; {region}; mode {mode}; normalization {value["normalization"]}; alignment {value["alignment"]}; {value["scope"]}-level transformations. '
                if kind=='difference':caption+='Signed difference is the second listed group minus the first.'
                if kind=='variability':caption+='Where available, envelopes show preparation SD (not confidence intervals); no SD for n < 2 or after group-only transformation.'
                sections.append(dict(kind='figure',png=figure_bytes(fig,options),caption=caption))
    regions=list(dict.fromkeys(region for value in result.modes.values() for region in value.get('regions',{})))
    for region in regions:
        for kind in ('group_overlay','difference'):
            options=FigureOptions(width_mm=210,height_mm=135,font_size=8)
            if kind=='difference' and len(project.groups)<2:continue
            fig=render_summary(result,region,kind,options)
            sections.append(dict(kind='figure',png=figure_bytes(fig,options),caption=f'Four-panel {kind.replace("_"," ")} comparison for {region}. Panels retain A original, B normalized, C aligned and D normalized then aligned. All use the original reference denominator and equivalent supported points. Reference: {result.labels[result.reference]}. Group-level settings and individual transformations are listed in the tables.'))
    return sections

def export_html(path,project,result):
    sections=report_content(project,result);parts=['<!doctype html><html lang="en"><meta charset="utf-8"><title>'+html.escape(project.title)+'</title><style>body{font:15px/1.5 Georgia,serif;max-width:1200px;margin:40px auto;padding:0 24px;color:#111;background:white}h1,h2{font-family:Arial,sans-serif;color:black}table{border-collapse:collapse;width:100%;margin:16px 0;font:12px/1.35 Arial,sans-serif;table-layout:auto}td,th{border:1px solid #d9d9d9;padding:7px;overflow-wrap:anywhere}th{background:#183e5b;color:white}tr:nth-child(even){background:#f4f6f8}figure{break-inside:avoid;margin:28px 0}img{width:100%;height:auto}figcaption{font-size:13px}@media print{body{margin:0}thead{display:table-header-group}}</style><h1>'+html.escape(project.title)+'</h1>'];fig_n=table_n=0
    for sec in sections:
        if sec['kind']=='prose':parts.append('<h2>'+html.escape(sec['title'])+'</h2><p>'+html.escape(sec['text'])+'</p>')
        elif sec['kind']=='table':
            table_n+=1;parts.append(f'<h2>Table {table_n} '+html.escape(sec['title'])+'</h2><table><thead><tr>'+''.join('<th>'+html.escape(str(v))+'</th>' for v in sec['headers'])+'</tr></thead><tbody>')
            for row in sec['rows']:parts.append('<tr>'+''.join('<td>'+html.escape(scalar(v))+'</td>' for v in row)+'</tr>')
            parts.append('</tbody></table>')
        else:
            fig_n+=1;parts.append('<figure><img alt="'+html.escape(sec['caption'])+'" src="data:image/png;base64,'+base64.b64encode(sec['png']).decode()+'"><figcaption>Figure '+str(fig_n)+'. '+html.escape(sec['caption'])+'</figcaption></figure>')
    parts.append('</html>');Path(path).write_text('\n'.join(parts),encoding='utf-8')

def export_docx(path,project,result):
    from docx import Document
    from docx.shared import Mm,Pt,RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    sections=report_content(project,result);doc=Document();section=doc.sections[0]
    section.page_width=Mm(297);section.page_height=Mm(210)
    section.top_margin=section.bottom_margin=Mm(16);section.left_margin=section.right_margin=Mm(17)
    for name in ('Normal','Title','Heading 1','Heading 2','Caption'):
        st=doc.styles[name];st.font.name='Calibri';st.font.color.rgb=RGBColor(0,0,0)
    doc.styles['Normal'].font.size=Pt(10);doc.styles['Normal'].paragraph_format.space_after=Pt(7)
    doc.add_paragraph(project.title,'Title');doc.add_paragraph('Scientific spectral comparability report')
    fig_n=table_n=0
    for sec in sections:
        if sec['kind']=='prose':doc.add_heading(sec['title'],1);doc.add_paragraph(sec['text'])
        elif sec['kind']=='table':
            table_n+=1;doc.add_heading(f'Table {table_n} '+sec['title'],2)
            t=doc.add_table(rows=1,cols=len(sec['headers']));t.style='Table Grid';t.autofit=False
            widths=[263/len(sec['headers'])]*len(sec['headers'])
            if len(widths)>5:widths=[263/len(widths)]*len(widths)
            for c,w in zip(t.columns,widths):c.width=Mm(w)
            for c,text in zip(t.rows[0].cells,sec['headers']):
                c.text=str(text);shading=OxmlElement('w:shd');shading.set(qn('w:fill'),'183E5B');c._tc.get_or_add_tcPr().append(shading)
                for r in c.paragraphs[0].runs:r.font.color.rgb=RGBColor(255,255,255);r.bold=True
            header=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(header)
            for row in sec['rows']:
                cells=t.add_row().cells
                for c,v in zip(cells,row):c.text=scalar(v)
            for row in t.rows:
                cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
                for c in row.cells:
                    for para in c.paragraphs:
                        para.paragraph_format.space_after=Pt(3);para.paragraph_format.space_before=Pt(3)
                        for r in para.runs:r.font.size=Pt(8)
            doc.add_paragraph()
        else:
            fig_n+=1;p=doc.add_paragraph();p.paragraph_format.keep_with_next=True
            p.add_run().add_picture(io.BytesIO(sec['png']),width=Mm(210))
            doc.add_paragraph(f'Figure {fig_n}. '+sec['caption'],'Caption')
    footer=section.footer.paragraphs[0];footer.text=f'NMR Similarity Lab {__version__} · '+result.at
    doc.save(path)
