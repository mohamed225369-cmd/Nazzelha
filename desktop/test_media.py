"""Exercise the actual bundled binaries with a self-generated, local media fixture."""
import functools, http.server, json, pathlib, subprocess, sys, tempfile, threading
import engine as e

def run(bundle=None):
    if bundle is not None:e.ROOT=pathlib.Path(bundle).resolve()
    for name in ("yt-dlp","ffmpeg","ffprobe","deno"):
        assert e.tool(name) and pathlib.Path(e.tool(name)).parent==e.ROOT/"tools",name
    ff=e.tool("ffmpeg");probe=e.tool("ffprobe")
    assert e.ffmpeg_ready()
    command=e.base_command()
    assert command[command.index("--ffmpeg-location")+1]==str(e.ROOT/"tools")
    assert command[command.index("--js-runtimes")+1]=="deno:"+e.tool("deno")
    subprocess.run([e.tool("deno"),"eval","console.log(6 * 7)"],check=True,timeout=30)
    with tempfile.TemporaryDirectory(prefix="Nazzelha media test ") as d:
        root=pathlib.Path(d);src=root/"src";out=root/"out";src.mkdir();out.mkdir()
        def ffmpeg(*args):
            subprocess.run([ff,"-hide_banner","-loglevel","error","-y",*args],check=True,timeout=60)
        ffmpeg("-f","lavfi","-i","color=c=black:s=160x120:r=10:d=1","-f","lavfi","-i","sine=frequency=440:duration=1","-c:v","mpeg4","-c:a","aac","-shortest",str(src/"fixture.mp4"))
        ffmpeg("-i",str(src/"fixture.mp4"),"-an","-c:v","copy",str(src/"only-video.mp4"))
        ffmpeg("-i",str(src/"fixture.mp4"),"-vn","-c:a","copy",str(src/"only-audio.m4a"))
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(src)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            base=f"http://127.0.0.1:{server.server_port}/"
            subprocess.run(command+["--no-simulate","-o",str(out/"video.%(ext)s"),"--",base+"fixture.mp4"],check=True,timeout=90)
            subprocess.run(command+["-x","--audio-format","mp3","-o",str(out/"audio.%(ext)s"),"--",base+"fixture.mp4"],check=True,timeout=90)
            # Two separate local streams: exercise yt-dlp's FFmpegMerger, not merely ffmpeg itself.
            info={"id":"fixture","title":"fixture","extractor":"generic","extractor_key":"Generic","webpage_url":base+"fixture.mp4","formats":[
                {"format_id":"video","url":base+"only-video.mp4","ext":"mp4","protocol":"http","vcodec":"mpeg4","acodec":"none","height":120,"width":160},
                {"format_id":"audio","url":base+"only-audio.m4a","ext":"m4a","protocol":"http","vcodec":"none","acodec":"aac","abr":96}
            ]}
            infofile=root/"fixture.info.json";infofile.write_text(json.dumps(info),encoding="utf-8")
            subprocess.run(command+["--load-info-json",str(infofile),"-f","video+audio","--merge-output-format","mp4","-o",str(out/"merged.%(ext)s")],check=True,timeout=90)
            for name,expected in (("video.mp4",{"video","audio"}),("audio.mp3",{"audio"}),("merged.mp4",{"video","audio"})):
                p=out/name;assert p.stat().st_size>0
                output=subprocess.check_output([probe,"-v","error","-show_entries","stream=codec_type","-of","json",str(p)],text=True,encoding="utf-8")
                assert {s["codec_type"] for s in json.loads(output)["streams"]}==expected,name
            print("PASS: bundled yt-dlp + FFmpeg/FFprobe direct download, MP3 conversion and separate-stream merging; bundled Deno executes JS.")
        finally:server.shutdown();server.server_close()
if __name__=="__main__":run(sys.argv[1] if len(sys.argv)>1 else None)
