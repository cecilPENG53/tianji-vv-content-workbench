#!/usr/bin/env python3
"""Prepare local video evidence; never claims to understand or transcribe it."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

def run(args, timeout=300):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if result.returncode: raise ValueError(result.stderr[-1500:])
    return result.stdout

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    p.add_argument('--output', required=True, help='New project directory outside the skill package')
    p.add_argument('--interval', type=float, default=3)
    p.add_argument('--max-frames', type=int, default=120)
    p.add_argument('--segment-seconds', type=int, default=300)
    a = p.parse_args()
    src = Path(a.video).expanduser().resolve()
    out = Path(a.output).expanduser().resolve()
    if not src.is_file(): raise ValueError('需要真实本地视频文件；不能把分享页面 URL 当成视频')
    package = Path(__file__).resolve().parents[1]
    if out == package or out.is_relative_to(package): raise ValueError('素材输出不能写入技能安装目录')
    if out.exists(): raise ValueError('输出目录已存在，请使用新的目录以保留旧证据')
    if a.interval <= 0 or a.max_frames < 16 or a.segment_seconds < 1: raise ValueError('参数超出范围')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise ValueError('需要 ffmpeg 和 ffprobe；未自动安装。也可使用 WorkBuddy 已有视频读取能力')
    data = json.loads(run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(src)]))
    if not any(s['codec_type'] == 'video' for s in data['streams']): raise ValueError('输入不含视频流')
    duration = float(data['format'].get('duration', 0))
    if duration <= 0: raise ValueError('无法确认时长')
    out.mkdir(parents=True)
    frames = out / 'frames'; frames.mkdir()
    # Dense opening samples do not stand in for continuous motion or sound.
    opening = [round(i * .2, 3) for i in range(15) if i * .2 < duration]
    available = max(1, a.max_frames - len(opening))
    # Reserve global samples through the tail, even at the minimum 16-frame budget.
    tail = max(0.0, duration - min(0.1, duration / 2))
    start = min(3.0, tail)
    count = min(available, max(1, int((tail - start) / a.interval) + 2))
    interval = (tail - start) / (count - 1) if count > 1 else None
    global_times = [tail] if count == 1 else [start + i * interval for i in range(count)]
    times = sorted(set(opening + [round(t, 6) for t in global_times]))
    records = []
    for index, t in enumerate(times):
        dest = frames / ('frame-%04d.jpg' % index)
        run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(t), '-i', str(src),
             '-frames:v', '1', '-vf', 'scale=1280:1280:force_original_aspect_ratio=decrease', str(dest)])
        if dest.is_file() and dest.stat().st_size:
            records.append({'file': str(dest.relative_to(out)), 'requested_time_seconds': t})
    has_audio = any(s['codec_type'] == 'audio' for s in data['streams'])
    if has_audio:
        run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(src), '-vn', '-ac', '1', '-ar', '16000', str(out/'audio.wav')], timeout=1800)
    clips = []
    if duration > a.segment_seconds:
        (out/'segments').mkdir()
        for index, start in enumerate(range(0, int(duration)+1, a.segment_seconds)):
            if start >= duration: break
            dest = out/'segments'/('part-%04d.mp4' % index)
            length = min(a.segment_seconds, duration-start)
            run(['ffmpeg','-nostdin','-v','error','-ss',str(start),'-i',str(src),'-t',str(length),
                 '-map','0:v:0','-map','0:a:0?','-c:v','libx264','-preset','fast','-crf','23','-c:a','aac',str(dest)],timeout=1800)
            clips.append({'file':str(dest.relative_to(out)),'start_seconds':start,'end_seconds':start+length})
    h = hashlib.sha256()
    with src.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    manifest = {'status':'prepared_not_analyzed','source':str(src),'source_sha256':h.hexdigest(),
                'duration_seconds':duration,'sampling_interval_seconds':interval,'frames':records,
                'audio':'audio.wav' if has_audio else None,'transcript':None,'segments':clips,
                'limits':['静帧是抽样，不能证明连续动作或完整前三秒视听事实。',
                          '音频尚未转写；需要真实音频理解或转写工具。',
                          '所有分段读取后才能声明已覆盖全片；观察时间须复核。']}
    (out/'evidence.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'manifest':str(out/'evidence.json'),'status':manifest['status'],'frames':len(records)},ensure_ascii=False))

if __name__ == '__main__':
    try: main()
    except (ValueError,OSError,subprocess.TimeoutExpired) as e: raise SystemExit('素材准备未完成：'+str(e))
