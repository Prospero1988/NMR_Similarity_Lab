"""Publication output from a frozen view, independent of analytical results."""
import io,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from nsl.figures import FigureOptions,render_current_view,export_current_view,stack_view_scene


class CurrentViewTests(unittest.TestCase):
    def scene(self):
        return dict(lines=[dict(x=np.linspace(0,1,2001),y=np.linspace(2,5,2001),label='Visible sample',color='#197c78',alpha=.7,dashed=True)],
                    bands=[],regions=[dict(low=.2,high=.4,color='#c084fc',kind='baseline',visible=False,label=''),
                                     dict(low=.6,high=.8,color='#67e8f9',kind='analysis',visible=False,label='Shown label')],
                    residual=[],x_limits=[.1,.9],y_limits=[1,6],residual_limits=[-1,1])
    def test_layout_uses_frozen_axes_full_data_and_independent_labels(self):
        scene=self.scene();o=FigureOptions(x_limits=[10,20],y_limits=[0,999],roi_shading=True)
        fig=render_current_view(scene,o);ax=fig.axes[0]
        np.testing.assert_allclose(ax.get_xlim(),[.9,.1]);np.testing.assert_allclose(ax.get_ylim(),[1,6])
        self.assertEqual(len(ax.lines[0].get_xdata()),2001);self.assertEqual(ax.lines[0].get_linestyle(),'--')
        self.assertEqual(len(ax.patches),0);self.assertEqual([t.get_text() for t in ax.texts],['Shown label'])
        self.assertEqual(ax.lines[0].get_color(),'#197c78')
    def test_all_formats_white_canvas_exact_raster_size_and_no_input_mutation(self):
        scene=self.scene();before=scene['lines'][0]['y'].copy();o=FigureOptions(width_mm=101.6,height_mm=76.2,dpi=150,transparent=True)
        with tempfile.TemporaryDirectory() as td:
            for extension in ('png','tiff','svg','pdf'):
                path=Path(td)/('view.'+extension);export_current_view(path,scene,o);self.assertGreater(path.stat().st_size,1000)
                if extension in ('png','tiff'):
                    with Image.open(io.BytesIO(path.read_bytes())) as im:self.assertEqual(im.size,(600,450));self.assertEqual(im.convert('RGB').getpixel((0,0)),(255,255,255))
            text=(Path(td)/'view.svg').read_text(encoding='utf-8');self.assertIn('<text',text);self.assertIn('Visible sample',text)
        np.testing.assert_array_equal(scene['lines'][0]['y'],before);self.assertTrue(o.transparent)
    def test_regions_enabled_are_drawn_and_unsupported_format_is_rejected(self):
        scene=self.scene();scene['regions'][0]['visible']=True;fig=render_current_view(scene)
        self.assertEqual(len(fig.axes[0].patches),1)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'view.gif'
            with self.assertRaises(ValueError):export_current_view(path,scene)
            self.assertFalse(path.exists())
    def test_narrow_ppm_zoom_has_distinguishable_tick_labels(self):
        scene=self.scene();scene['x_limits']=[.54321,.54329]
        ax=render_current_view(scene).axes[0];formatter=ax.xaxis.get_major_formatter()
        self.assertNotEqual(formatter(.54321),formatter(.54329))
    def test_stack_rebuilds_curves_translates_viewports_and_preserves_input(self):
        scene=self.scene();curve=scene['lines'][0];curve['mask']=np.ones(2001,bool);curve['mask'][900:1100]=False
        overlay={**curve,'y':curve['y']+1,'label':'Before baseline'}
        curves=[curve,{**curve,'overlays':[overlay]}];original=curve['y'].copy()
        stacked=stack_view_scene(curves,scene,20.)
        self.assertEqual(len(stacked['lines']),6)  # two segments per source/overlay
        np.testing.assert_array_equal(stacked['lines'][2]['y'],original[:900]+20)
        np.testing.assert_allclose(stacked['lines'][4]['y'],original[:900]+21)
        self.assertEqual(stacked['x_limits'],scene['x_limits']);self.assertEqual(stacked['y_limits'],[1,26])
        self.assertEqual(stacked['lines'][4]['clip_y'],[21,26])
        np.testing.assert_array_equal(curve['y'],original);self.assertEqual(scene['y_limits'],[1,6])
        self.assertFalse(any(np.any((line['x']>.45)&(line['x']<.549)) for line in stacked['lines']))
    def test_automatic_stack_uses_y_window_and_rejects_empty_range(self):
        scene=self.scene();curve=scene['lines'][0];curve['y'][0]=1e6
        stacked=stack_view_scene([curve,curve],scene)
        self.assertAlmostEqual(stacked['stack_offset'],5.5)
        scene['x_limits']=[2,3]
        with self.assertRaises(ValueError):stack_view_scene([curve],scene)
        with self.assertRaises(ValueError):stack_view_scene([curve],scene,-1)
    def test_tall_in_range_peak_does_not_reset_zoom_or_invade_next_spectrum(self):
        scene=self.scene();scene['x_limits']=[.1,.9];scene['y_limits']=[-2,40]
        curve=scene['lines'][0];curve['y'][1000]=6000;original=curve['y'].copy()
        stacked=stack_view_scene([curve]*6,scene,10)
        self.assertEqual(stacked['y_limits'],[-2,90]);self.assertEqual(stacked['lines'][3]['clip_y'],[28,70])
        fig=render_current_view(stacked);ax=fig.axes[0];fig.canvas.draw()
        np.testing.assert_array_equal(ax.lines[3].get_ydata(),original+30)
        np.testing.assert_allclose(ax.lines[3].get_clip_box().extents,
            [*ax.transData.transform((.9,28)),*ax.transData.transform((.1,70))])
        self.assertEqual(scene['y_limits'],[-2,40]);np.testing.assert_array_equal(curve['y'],original)
        automatic=stack_view_scene([curve]*6,scene)
        self.assertAlmostEqual(automatic['stack_offset'],46.2)
        full=stack_view_scene([curve]*6,scene,10,preserve_y=False)
        self.assertGreater(full['y_limits'][1],6000);self.assertNotIn('clip_y',full['lines'][0])


if __name__=='__main__':unittest.main()
