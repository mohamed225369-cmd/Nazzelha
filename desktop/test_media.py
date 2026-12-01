"""Exercise the bundled extractor with a self-generated, local media fixture."""
import contextlib, functools, http.server, pathlib, subprocess, tempfile, threading
import engine as e
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);src=root/"src";out=root/"out";src.mkdir();out.mkdir()
    ff=e.tool("ffmpeg")
    assert ff and e.tool("ffprobe"),"CI needs FFmpeg"
    subprocess.run([ff,"-hide_banner","-loglevel","error","-f","lavfi","-i","color=c=black:s=160x120:r=10:d=1","-f","lavfi","-i","sine=frequency=440:duration=1","-c:v","mpeg4","-c:a","aac","-shortest",str(src/"fixture.mp4")],check=True)
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(src)))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url=f"http://127.0.0.1:{server.server_port}/fixture.mp4"
        subprocess.run(e.base_command()+["--no-simulate","-o",str(out/"video.%(ext)s"),"--",url],check=True,timeout=90)
        subprocess.run(e.base_command()+["-x","--audio-format","mp3","-o",str(out/"audio.%(ext)s"),"--",url],check=True,timeout=90)
        for name in ("video.mp4","audio.mp3"):
            f=out/name;assert f.stat().st_size>0
            subprocess.run([e.tool("ffprobe"),"-v","error",str(f)],check=True)
    finally:server.shutdown();server.server_close()
