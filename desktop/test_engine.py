import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import engine as e
class Tests(unittest.TestCase):
    def test_platforms(self):
        for u,p in [("https://www.youtube.com/watch?v=abc","YouTube"),("https://youtu.be/abc","YouTube"),("https://www.instagram.com/reel/abc/","Instagram"),("https://vm.tiktok.com/abc/","TikTok"),("https://www.facebook.com/share/v/abc/","Facebook")]:self.assertEqual(e.platform(u),p)
        for u in ["http://youtube.com/watch?v=x","https://youtube.com.evil.test/watch?v=x","https://youtube.com@evil.test/watch?v=x","https://localhost/x","https://www.youtube.com/playlist?list=x","https://www.youtube.com:8443/watch?v=x"]:
            with self.assertRaises(ValueError):e.platform(u)
    def test_source_choices(self):
        data={"formats":[{"format_id":"22","vcodec":"h264","acodec":"aac","height":720,"ext":"mp4","url":"x"},{"format_id":"137","vcodec":"h264","acodec":"none","height":1080,"ext":"mp4","url":"x"},{"format_id":"140","vcodec":"none","acodec":"aac","abr":128,"ext":"m4a","url":"x"},{"format_id":"bad","has_drm":True,"vcodec":"x","acodec":"x","height":9999,"url":"x"},{"format_id":"bad+selector","vcodec":"x","url":"x"}]}
        plain=e.choices(data,False);full=e.choices(data,True)
        self.assertEqual({c.selector for c in plain},{"22","137","140"})
        self.assertIn("137+bestaudio",{c.selector for c in full})
        self.assertTrue(any(c.convert for c in full));self.assertFalse(any(c.convert for c in plain))
        self.assertFalse(any("9999" in c.label for c in full))
        with self.assertRaises(ValueError):e.choices({"_type":"playlist","entries":[]},True)
    def test_bundle_only(self):
        with tempfile.TemporaryDirectory(prefix="tools path ") as d,patch.object(e,"ROOT",Path(d)),patch.object(e.shutil,"which",side_effect=AssertionError("PATH lookup forbidden")):
            self.assertIsNone(e.tool("ffmpeg"))
            (Path(d)/"tools").mkdir()
            suffix=".exe" if e.os.name=="nt" else ""
            for name in ("yt-dlp","ffmpeg","ffprobe","deno"):
                (Path(d)/"tools"/(name+suffix)).touch()
            args=e.base_command()
            self.assertEqual(args[args.index("--ffmpeg-location")+1],str((Path(d)/"tools").resolve()))
            self.assertEqual(args[args.index("--js-runtimes")+1],"deno:"+e.tool("deno"))
            self.assertTrue(e.ffmpeg_ready())
            (Path(d)/"tools"/("ffprobe"+suffix)).unlink()
            with self.assertRaises(RuntimeError):e.base_command()
    def test_command(self):
        with tempfile.TemporaryDirectory() as d,patch.object(e,"base_command",return_value=["engine"]),patch.object(e,"ffmpeg_ready",return_value=True):
            c=e.Choice("MP3","140","Audio only",True)
            args=e.download_command("https://youtu.be/abc",c,Path(d))
            self.assertIn("mp3",args);self.assertEqual(args[-2:],["--","https://youtu.be/abc"])
            with self.assertRaises(ValueError):e.download_command("https://youtu.be/abc",e.Choice("bad","x;cmd","Audio only"),Path(d))
if __name__=="__main__":unittest.main()
