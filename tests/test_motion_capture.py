"""A visible DOM rectangle must not make a blank screenshot pass."""
import io
import unittest
from PIL import Image,ImageDraw
from scripts.check_motion_finish import sidebar_pixels


class MotionCaptureTests(unittest.TestCase):
    def png(self,image):
        buffer=io.BytesIO()
        image.save(buffer,format='PNG')
        return buffer.getvalue()

    def test_white_raster_is_rejected_even_with_a_valid_dom_rectangle(self):
        image=Image.new('RGB',(100,100),'white')
        marks=[{'name':'heading','rect':dict(x=10,y=10,right=50,bottom=30)}]
        self.assertFalse(sidebar_pixels(self.png(image),marks,1)[0]['painted'])

    def test_real_ink_is_measured_at_device_pixel_ratio(self):
        image=Image.new('RGB',(125,125),'white')
        ImageDraw.Draw(image).rectangle((25,25,40,40),fill='#134e2a')
        marks=[{'name':'logo','rect':dict(x=20,y=20,right=40,bottom=40)}]
        self.assertTrue(sidebar_pixels(self.png(image),marks,1.25)[0]['painted'])

    def test_offscreen_landmark_is_rejected(self):
        image=Image.new('RGB',(100,100),'white')
        marks=[{'name':'logo','rect':dict(x=-40,y=10,right=0,bottom=50)}]
        with self.assertRaises(AssertionError):sidebar_pixels(self.png(image),marks,1)
