"""Independent publication rendering from full-resolution analytical arrays.

Figure canvas/style conventions adapted from qNMR Lab report_figures.py (MIT).
No Qt screenshots or display-downsampled data enter this module.
"""
from dataclasses import dataclass,asdict
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import re
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib import rc_context
from matplotlib.ticker import FormatStrFormatter
from matplotlib.patches import Rectangle
from .grid import runs
from .analysis import local_similarity,multivariate

@dataclass
class FigureOptions:
    width_mm:float=180
    height_mm:float=95
    dpi:int=300
    font_family:str='DejaVu Sans'
    font_size:float=9
    line_width:float=.8
    axis_width:float=.7
    tick_decimals:int=2
    x_limits:list|None=None
    y_limits:list|None=None
    legend:bool=True
    legend_location:str='best'
    intensity_axis:bool=True
    grid:bool=False
    roi_shading:bool=False
    roi_labels:bool=False
    envelope:str='sd'
    stack_offset:float=0.
    stack_preserve_y:bool=True
    panel_label:str=''
    transparent:bool=False
    colors:list|None=None
    rasterize_dense:bool=False
    @classmethod
    def single_column(cls):return cls(width_mm=85,height_mm=65,font_size=8)
    @classmethod
    def double_column(cls):return cls(width_mm=180,height_mm=95)
    def validate(self):
        if self.dpi not in (150,300,600,1200):raise ValueError('DPI must be 150, 300, 600 or 1200.')
        if not 30<=self.width_mm<=500 or not 30<=self.height_mm<=500:raise ValueError('Figure dimensions must be 30–500 mm.')
        if self.line_width<=0 or self.font_size<=0 or self.axis_width<=0:raise ValueError('Invalid figure typography or line width.')

def _style(ax,o,ppm=True):
    ax.set_facecolor('none' if o.transparent else 'white')
    if o.grid:ax.grid(True,alpha=.2)
    else:ax.grid(False)
    ax.spines[['top','right']].set_visible(False)
    for spine in ax.spines.values():spine.set_color('black');spine.set_linewidth(o.axis_width)
    ax.tick_params(colors='black',width=o.axis_width,labelsize=o.font_size)
    if ppm:
        ax.set_xlabel('δ ¹H (ppm)',color='black');ax.set_ylabel('Intensity (a.u.)',color='black')
        ax.invert_xaxis();ax.xaxis.set_major_formatter(FormatStrFormatter(f'%.{o.tick_decimals}f'))
        if o.x_limits:ax.set_xlim(max(o.x_limits),min(o.x_limits))
        if o.y_limits:ax.set_ylim(o.y_limits)
        if not o.intensity_axis:ax.yaxis.set_visible(False);ax.spines['left'].set_visible(False)
    if o.panel_label:ax.text(-.08,1.02,o.panel_label,transform=ax.transAxes,fontweight='bold',va='bottom')

def _lines(ax,grid,y,mask,segments,label,color,o,offset=0.):
    first=True
    for seg in np.unique(segments[mask]):
        for index in runs(mask&(segments==seg)):
            ax.plot(grid[index],y[index]+offset,lw=o.line_width,color=color,label=label if first else None,
                    rasterized=o.rasterize_dense and len(index)>50000)
            first=False

def render(result,mode,region,kind='group_overlay',options=None,entities=None,metric='pearson',window_ppm=.1):
    o=options or FigureOptions();o.validate()
    if kind=='multi_panel':return render_summary(result,region,'group_overlay',o)
    if mode not in result.modes or 'error' in result.modes[mode]:raise ValueError('The selected analytical mode is unavailable.')
    data=result.modes[mode]['regions'][region];mask=data['mask'];values=data['values'];segments=data['segments'];grid=result.grid
    ids=entities or ([k for k in values if k.startswith('group:')] if kind not in ('individual_overlay','stacked') else [k for k in values if ':' not in k])
    if entities is None and result.reference in ids:ids=[result.reference]+[key for key in ids if key!=result.reference]
    if not ids:raise ValueError('No entities selected for figure.')
    palette=o.colors or ['#183e5b','#197c78','#b35a1f','#8053a1','#a33657','#5c752c']
    with rc_context({'font.family':o.font_family,'font.size':o.font_size,'svg.fonttype':'none','pdf.fonttype':42}):
        fig=Figure(figsize=(o.width_mm/25.4,o.height_mm/25.4),layout='constrained',facecolor='none' if o.transparent else 'white');FigureCanvasAgg(fig)
        ax=fig.add_subplot();ppm=True
        if kind in ('group_overlay','individual_overlay','stacked','variability','roi'):
            for i,key in enumerate(ids):
                color=palette[i%len(palette)];offset=i*o.stack_offset if kind=='stacked' else 0.
                _lines(ax,grid,values[key],mask,segments,result.labels[key],color,o,offset)
                if kind=='variability' and key in data['variability']:
                    v=data['variability'][key]
                    low=values[key]-v['sd'] if o.envelope=='sd' and v['sd'] is not None else v['minimum'] if o.envelope=='minmax' else None
                    high=values[key]+v['sd'] if o.envelope=='sd' and v['sd'] is not None else v['maximum'] if o.envelope=='minmax' else None
                    if low is not None:
                        for index in runs(mask):ax.fill_between(grid[index],low[index],high[index],color=color,alpha=.18,label=None)
        elif kind in ('difference','absolute_difference','squared_residual'):
            if len(ids)<2:raise ValueError('Select two spectra for residuals.')
            y=values[ids[1]]-values[ids[0]]
            if kind=='absolute_difference':y=np.abs(y)
            elif kind=='squared_residual':y=y*y
            _lines(ax,grid,y,mask,segments,f'{result.labels[ids[1]]} − {result.labels[ids[0]]}',palette[0],o)
            ax.axhline(0,color='#929ca6',lw=.5)
        elif kind=='similarity_matrix':
            from .metrics import metrics
            a=np.array([[metrics(values[x][mask],values[y][mask],data['denominator'])[metric] for y in ids] for x in ids],float)
            im=ax.imshow(np.ma.masked_invalid(a),cmap='viridis' if metric in ('pearson','cosine') else 'magma_r',aspect='equal')
            fig.colorbar(im,ax=ax,label=metric);labels=[result.labels[k] for k in ids]
            ax.set_xticks(range(len(ids)),labels,rotation=35,ha='right');ax.set_yticks(range(len(ids)),labels)
            if len(ids)<=10:
                for i in range(len(ids)):
                    for j in range(len(ids)):ax.text(j,i,f'{a[i,j]:.5g}' if np.isfinite(a[i,j]) else 'undefined',ha='center',va='center',fontsize=max(5,o.font_size-2),bbox=dict(facecolor='white',alpha=.75,edgecolor='none',pad=.3))
            ppm=False
        elif kind=='local_similarity':
            if len(ids)<2:raise ValueError('Select two entities.')
            rows=local_similarity(grid,values[ids[0]],values[ids[1]],window_ppm,data['denominator'],mask)
            ax.plot([r['ppm'] for r in rows],[r[metric] if r[metric] is not None else np.nan for r in rows],color=palette[0],lw=o.line_width)
            ax.set_ylabel(metric)
        elif kind=='shifts':
            rows=[r for r in result.transformations if r['mode']==mode and r.get('shift_ppm') is not None and (r['region']=='Global' or r['region']==region)]
            ax.barh(range(len(rows)),[r['shift_ppm'] for r in rows],color=palette[0]);ax.set_yticks(range(len(rows)),[r['label'] for r in rows]);ax.set_xlabel('Shift added to comparison axis (ppm)');ppm=False
        elif kind=='pca':
            mv=multivariate({k:values[k] for k in ids},mask);scores=mv['scores']
            ax.scatter(scores[:,0],scores[:,1],color=palette[0])
            for i,key in enumerate(ids):ax.annotate(result.labels[key],scores[i],fontsize=max(6,o.font_size-1))
            ax.set_xlabel(f'PC1 ({100*mv["explained"][0]:.1f}%)');ax.set_ylabel(f'PC2 ({100*mv["explained"][1]:.1f}%)');ppm=False
        elif kind=='clustering':
            from scipy.cluster.hierarchy import dendrogram
            mv=multivariate({k:values[k] for k in ids},mask);dendrogram(mv['linkage'],labels=[result.labels[k] for k in ids],ax=ax,leaf_rotation=30)
            ax.set_ylabel('Euclidean distance · average linkage');ppm=False
        elif kind=='mode_comparison':
            rows=[r for r in result.rows if r['region']==region and r['kind']=='group_mean']
            ax.bar([r['mode'] for r in rows],[r[metric] if r[metric] is not None else np.nan for r in rows],color=[palette[i%len(palette)] for i in range(len(rows))]);ax.set_ylabel(metric);ax.set_xlabel('Analytical mode');ppm=False
        else:raise ValueError('Unknown publication figure type: '+kind)
        _style(ax,o,ppm)
        if ppm:
            # Keep disjoint ROIs as separate line segments, with honest physical coordinates.
            if not o.x_limits:ax.set_xlim(float(grid[mask][-1]),float(grid[mask][0]))
            if o.roi_shading:
                for i,index in enumerate(runs(mask)):
                    ax.axvspan(grid[index[0]],grid[index[-1]],alpha=.06,color=palette[0])
                    if o.roi_labels:ax.text(np.mean(grid[index]),.97,f'ROI {i+1}',transform=ax.get_xaxis_transform(),ha='center',va='top')
        if o.legend and kind in ('group_overlay','individual_overlay','stacked','variability','roi','difference','absolute_difference','squared_residual'):
            ax.legend(frameon=False,loc=o.legend_location,fontsize=max(6,o.font_size-1))
    return fig

def figure_bytes(fig,options=None,format='png'):
    o=options or FigureOptions();buf=BytesIO()
    with rc_context({'svg.fonttype':'none','pdf.fonttype':42}):fig.savefig(buf,format=format,dpi=o.dpi,transparent=o.transparent,facecolor='none' if o.transparent else 'white')
    return buf.getvalue()


def stack_view_scene(curves,scene,offset=0.,preserve_y=True):
    """Stack independent visible spectra over the frozen ppm viewport.

    Keep each curve's Y viewport by clipping its artist, not changing its data.
    The aggregate axis includes all translated viewports, without fitting tall
    off-screen peaks. Full-amplitude fitting is an explicit alternative.
    """
    if not np.isfinite(offset) or offset<0:raise ValueError('Stack offset must be finite and non-negative.')
    low,high=sorted(scene['x_limits'])
    ylow,yhigh=sorted(scene['y_limits'])
    if not np.isfinite([ylow,yhigh]).all() or yhigh<=ylow:raise ValueError('Invalid intensity viewport.')
    def window_values(curve):
        x,y=curve['x'],curve['y'];mask=curve.get('mask',np.ones(len(x),bool))&np.isfinite(x)&np.isfinite(y)
        x=x[mask];y=y[mask]
        if not len(x) or x[-1]<low or x[0]>high:return np.array([])
        # Include the bounding samples for sub-grid zooms without extrapolation.
        a=max(0,int(np.searchsorted(x,low))-1);b=min(len(x),int(np.searchsorted(x,high,side='right'))+1)
        return y[a:b]
    selected=[(curve,window_values(curve)) for curve in curves]
    selected=[(curve,values) for curve,values in selected if len(values)]
    if not selected:raise ValueError('No visible spectra have data in the current ppm range.')
    amplitude=yhigh-ylow if preserve_y else max(float(np.ptp(values)) for _,values in selected)
    actual=offset if offset>0 else max(.01,1.1*amplitude)
    out={key:deepcopy(value) for key,value in scene.items() if key not in ('lines','bands','residual')}
    out.update(lines=[],bands=[],residual=[],stack_offset=actual,stack_preserve_y=preserve_y)
    limits=[]
    for i,(curve,_) in enumerate(selected):
        for source in [curve]+curve.get('overlays',[]):
            x,y=source['x'],source['y'];mask=source.get('mask',np.ones(len(x),bool))&np.isfinite(x)&np.isfinite(y)
            segments=source.get('segments',np.zeros(len(x),int));first=True
            for segment in np.unique(segments[mask]):
                for index in runs(mask&(segments==segment)):
                    out['lines'].append(dict(x=x[index].copy(),y=y[index]+i*actual,label=source['label'] if first else None,
                        color=source['color'],alpha=source['alpha'],dashed=source.get('dashed',False)))
                    if preserve_y:out['lines'][-1]['clip_y']=[ylow+i*actual,yhigh+i*actual]
                    first=False
            values=window_values(source)
            if len(values):limits.extend((float(np.min(values)+i*actual),float(np.max(values)+i*actual)))
    if preserve_y:out['y_limits']=[ylow,yhigh+(len(selected)-1)*actual]
    else:
        bottom,top=min(limits),max(limits);padding=max((top-bottom)*.05,.01)
        out['y_limits']=[bottom-padding,top+padding]
    return out


def render_current_view(scene,options=None):
    """Render a frozen full-resolution display scene, without reselecting entities.

    Selection, offsets, masks, segments and limits come from the plot snapshot.
    FigureOptions controls publication typography and page size only.
    """
    o=options or FigureOptions();o.validate()
    if not scene['lines']:raise ValueError('No visible spectral curves to export.')
    with rc_context({'font.family':o.font_family,'font.size':o.font_size,'svg.fonttype':'none','pdf.fonttype':42}):
        fig=Figure(figsize=(o.width_mm/25.4,o.height_mm/25.4),layout='constrained',facecolor='white');FigureCanvasAgg(fig)
        if scene.get('residual'):
            ax,residual=fig.subplots(2,1,sharex=True,gridspec_kw={'height_ratios':[3,1]})
        else:ax=fig.add_subplot();residual=None
        for line in scene['lines']:
            artist,=ax.plot(line['x'],line['y'],color=line['color'],alpha=line['alpha'],lw=o.line_width,
                    linestyle='--' if line['dashed'] else '-',label=line['label'],
                    rasterized=o.rasterize_dense and len(line['x'])>50000)
            if 'clip_y' in line:
                # Each translated viewport clips its own tall peaks. Do not clamp
                # arrays (flat plateaus) or delete samples (spurious gap bridges).
                low,high=sorted(scene['x_limits']);bottom,top=line['clip_y']
                artist.set_clip_path(Rectangle((low,bottom),high-low,top-bottom,transform=ax.transData))
        for band in scene.get('bands',[]):
            ax.fill_between(band['x'],band['low'],band['high'],color=band['color'],alpha=.14)
        for region in scene.get('regions',[]):
            if region['visible']:
                ax.axvspan(region['low'],region['high'],color=region['color'],alpha=.08,zorder=-5)
                for edge in (region['low'],region['high']):
                    ax.axvline(edge,color=region['color'],lw=.7,ls='--' if region['kind']=='baseline' else '-',zorder=-4)
            if region.get('label'):
                ax.text(region['low'],.97,region['label'],transform=ax.get_xaxis_transform(),rotation=90,
                        ha='right',va='top',color='#526176',fontsize=max(6,o.font_size-1),clip_on=True)
        _style(ax,o)
        ax.set_xlim(max(scene['x_limits']),min(scene['x_limits']));ax.set_ylim(scene['y_limits'])
        span=float(np.ptp(scene['x_limits']))
        decimals=max(o.tick_decimals,min(12,int(np.ceil(-np.log10(span/5))))) if span>0 else o.tick_decimals
        ax.xaxis.set_major_formatter(FormatStrFormatter(f'%.{decimals}f'))
        if o.legend:
            handles,labels=ax.get_legend_handles_labels()
            if handles:ax.legend(handles,labels,frameon=False,loc=o.legend_location,fontsize=max(6,o.font_size-1))
        if residual is not None:
            for line in scene['residual']:
                residual.plot(line['x'],line['y'],color=line['color'],lw=o.line_width)
            _style(residual,o,ppm=False);residual.set_ylabel('y − x');residual.set_xlabel('δ ¹H (ppm)')
            residual.xaxis.set_major_formatter(FormatStrFormatter(f'%.{decimals}f'))
            residual.set_ylim(scene['residual_limits']);ax.set_xlabel('')
        return fig


def export_current_view(path,scene,options=None):
    o=options or FigureOptions();fmt=Path(path).suffix.lower().lstrip('.')
    if fmt not in ('png','tif','tiff','svg','pdf'):raise ValueError('Use PNG, TIFF, SVG or PDF.')
    # Current-view exports always use a white publication canvas.
    o=FigureOptions(**{**asdict(o),'transparent':False})
    fig=render_current_view(scene,o);Path(path).write_bytes(figure_bytes(fig,o,fmt));return Path(path)

def render_summary(result,region,kind='group_overlay',options=None):
    """Four separate analytical panels; neither modes nor ROI segments are stitched."""
    o=options or FigureOptions(width_mm=180,height_mm=140)
    palette=o.colors or ['#183e5b','#197c78','#b35a1f','#8053a1']
    with rc_context({'font.family':o.font_family,'font.size':o.font_size,'svg.fonttype':'none','pdf.fonttype':42}):
        fig=Figure(figsize=(o.width_mm/25.4,o.height_mm/25.4),layout='constrained',facecolor='white');FigureCanvasAgg(fig)
        for ax,mode in zip(fig.subplots(2,2).ravel(),'ABCD'):
            value=result.modes[mode]
            if 'error' in value or region not in value.get('regions',{}):
                ax.text(.5,.5,f'Mode {mode} unavailable',ha='center',transform=ax.transAxes);ax.set_axis_off();continue
            data=value['regions'][region];ids=[k for k in data['values'] if k.startswith('group:')];mask=data['mask']
            if result.reference in ids:ids=[result.reference]+[key for key in ids if key!=result.reference]
            if kind=='difference' and len(ids)>1:
                y=data['values'][ids[1]]-data['values'][ids[0]]
                _lines(ax,result.grid,y,mask,data['segments'],'y − x',palette[0],o)
            else:
                for i,key in enumerate(ids):_lines(ax,result.grid,data['values'][key],mask,data['segments'],result.labels[key],palette[i%len(palette)],o)
            _style(ax,o);ax.set_xlim(float(result.grid[mask][-1]),float(result.grid[mask][0]))
            ax.set_title(f'{mode} · {value["normalization"]} · {value["alignment"]}',fontsize=o.font_size)
            if o.legend:ax.legend(frameon=False,fontsize=max(5,o.font_size-2))
    return fig

def export_figure(path,result,mode,region,kind='group_overlay',options=None,**kwargs):
    o=options or FigureOptions();fmt=Path(path).suffix.lower().lstrip('.')
    if fmt not in ('png','tif','tiff','svg','pdf'):raise ValueError('Use PNG, TIFF, SVG or PDF.')
    fig=render(result,mode,region,kind,o,**kwargs);Path(path).write_bytes(figure_bytes(fig,o,fmt));return Path(path)

def batch_export(directory,result,options=None,kinds=('group_overlay','difference'),formats=('png',)):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True);paths=[]
    for mode,value in result.modes.items():
        if 'error' in value:continue
        for region in value['regions']:
            safe=re.sub(r'[^\w.-]+','_',region)
            for kind in kinds:
                for fmt in formats:paths.append(export_figure(directory/f'{mode}_{safe}_{kind}.{fmt}',result,mode,region,kind,options))
    return paths
