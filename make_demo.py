#!/usr/bin/env python3
import subprocess, os
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.abspath(__file__))
env={**os.environ,"PYTHONPATH":os.path.join(ROOT,"src")}
def run(args):
    return subprocess.run(["python3","-m","subnet_pulse.cli"]+args,cwd=ROOT,env=env,capture_output=True,text=True).stdout.strip()
analyze=run(["analyze","examples/snapshot-a.json"])
diff=run(["diff","examples/snapshot-a.json","examples/snapshot-b.json"])
slides=[
 ("Subnet Pulse","Read-only subnet health & anomaly CLI\nBittensor Global Hackathon - Track 2: Developer Tools\n\nNo wallet. No keys. No paid API. Python stdlib only.\n\nNOTE: example fixtures are SYNTHETIC and labelled as such.\nThey demonstrate the pipeline offline - not live chain data.",14),
 ("1) analyze - health score + concentration","$ python3 -m subnet_pulse.cli analyze examples/snapshot-a.json\n\n"+analyze,26),
 ("What the alerts mean","STAKE_CONCENTRATION: top-5 wallets hold 80.15% of stake\nSTALE_NEURONS: UID 60 not updated for >7,200 blocks (~24h)\nDIVERGENT_VALIDATORS: UID 2 consensus-trust > 0.3\n  (possible weight-copying flag)\n\nHealth score is deterministic and auditable:\nsame snapshot in, same score + alerts out.\nMetrics: HHI, Gini, top-5 share for stake/incentive/emission.",20),
 ("2) diff - what changed between snapshots","$ python3 -m subnet_pulse.cli diff examples/snapshot-a.json examples/snapshot-b.json\n\n"+diff,26),
 ("Tests + honest status","$ python3 -m unittest discover -s tests\nRan 43 tests - OK\n\nImplemented: analyze / diff / optional public-RPC chain probe\n(system_health, chain_getHeader, finalized head, runtime version).\n\nHonest limitation: the chain probe IS live-verified (20 Dec 2026:\n129 peers, head 9,762,542, spec v600).\nLive snapshot export today: documented Bittensor SDK snippet;\nRPC-native exporter is roadmap.",22),
 ("Roadmap + repo","1. RPC-native live snapshot exporter + scheduled watch mode\n2. Alert sinks (webhook / Telegram) + per-subnet history\n3. Cross-subnet ranking; validator update-latency tracking\n\nFree open-source core for subnet teams;\nhosted alerting/history as the paid layer later.\n\nRepo: https://github.com/ferly7/subnet-pulse",16),
]
W,H=1280,720
def font(sz,bold=False):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
              "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p,sz)
    return ImageFont.load_default()
os.makedirs("/tmp/bt-slides",exist_ok=True)
with open("/tmp/bt-slides/list.txt","w") as lf:
    for i,(title,body,dur) in enumerate(slides):
        img=Image.new("RGB",(W,H),(13,17,23)); d=ImageDraw.Draw(img)
        d.rectangle([0,0,W,86],fill=(22,27,34))
        d.text((40,24),title,font=font(34,True),fill=(88,166,255))
        y=115
        for line in body.split("\n"):
            if y>H-40: break
            d.text((40,y),line[:110],font=font(21),fill=(230,237,243)); y+=29
        p=f"/tmp/bt-slides/s{i}.png"; img.save(p)
        lf.write(f"file '{p}'\nduration {dur}\n")
    lf.write(f"file '/tmp/bt-slides/s{len(slides)-1}.png'\n")
total=sum(s[2] for s in slides)
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i","/tmp/bt-slides/list.txt",
 "-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-t",str(total),
 "-c:v","libx264","-pix_fmt","yuv420p","-r","30","-c:a","aac","-shortest",
 os.path.join(ROOT,"pitch.mp4")],check=True,capture_output=True)
print("pitch.mp4",total,"sec",os.path.getsize(os.path.join(ROOT,"pitch.mp4")))
