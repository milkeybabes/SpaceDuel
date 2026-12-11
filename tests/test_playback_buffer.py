import unittest
from array import array
from sound_test import playback_buffer

class PlaybackBufferTests(unittest.TestCase):
    def test_mono_unchanged(self):
        pcm = array('h', [-32768, -1, 0, 1, 32767])
        self.assertEqual(playback_buffer(pcm, 1), pcm.tobytes())
    def test_stereo_interleaved(self):
        pcm = array('h', [-32768, -1, 0, 1, 32767])
        out = array('h'); out.frombytes(playback_buffer(pcm, 2))
        self.assertEqual(out[0::2], pcm)
        self.assertEqual(out[1::2], pcm)
        self.assertEqual(len(out), 2*len(pcm))
    def test_reject_other_layout(self):
        with self.assertRaises(ValueError):
            playback_buffer(array('h'), 6)
