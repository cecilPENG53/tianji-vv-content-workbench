"""Configurable spoken-unit estimates, never a measured audio duration."""
import re
from common import require

def estimate(text,target=None,rate=4.0,pause_seconds=8.0,measured_seconds=None):
    require(type(rate) in (int,float) and rate>0 and type(pause_seconds) in (int,float) and pause_seconds>=0,'语速与停顿参数不正确')
    spoken=re.sub(r'\[[^\]]*\]|【[^】]*】','',text)
    chinese=len(re.findall(r'[\u4e00-\u9fff]',spoken))
    english=len(re.findall(r'[A-Za-z]+',spoken))
    digits=len(re.findall(r'\d',spoken))
    units=chinese+english+digits
    estimated=units/rate+pause_seconds
    if measured_seconds is not None: require(type(measured_seconds) in (int,float) and measured_seconds>0,'试读时长必须大于0')
    actual=measured_seconds if measured_seconds is not None else estimated
    return dict(chinese_characters=chinese,english_words=english,digit_units=digits,spoken_units=units,estimated_seconds=round(estimated,3),range_seconds=[round(units/4.5+pause_seconds,3),round(units/3.5+pause_seconds,3)],measured_seconds=measured_seconds,target_seconds=target,exceeds_target=target is not None and actual>target,budget_units=max(0,int((target-pause_seconds)*rate)) if target else None,assumption='汉字/英语单词/逐位数字各一单位；忽略方括号舞台说明；字幕不重复计数。数字实际读法与用户试读优先。',next_action='压缩保留论点，或明确选择长版' if target is not None and actual>target else '用户试读复核')

def check_shots(segments,shots):
    ids={s['id'] for s in segments}; end=0
    for shot in shots:
        require(shot['segment_id'] in ids and shot['subtitle_segment_id']==shot['segment_id'],'口播与字幕必须引用同一段落')
        require(abs(shot['start']-end)<1e-6 and shot['end']>shot['start'],'时间码须从0连续排列、无负数或重叠；停顿计入镜头时长')
        end=shot['end']
    if shots: require({x['segment_id'] for x in shots}==ids,'分镜遗漏正文段落')
    return dict(total_seconds=end,measured=False)
