# -*- coding: utf-8 -*-
"""v3 動畫版時間軸：照 mv/anime-plan.md 的逐鏡表，寫 mv/timeline_v3.json（合成頁與 H3 spec、骨架 cue 都讀這份）。
每鏡：id、t0、t1、kind（h3／rig）、frame（H3 首幀插圖 id，H3 片段還沒選定時合成頁用它推鏡代替）、zone（字幕區）、
tx（進場轉場 fade／pixel／glitch／cut）、sec（段落：intro verse pre chorus inter bridge final outro，決定字幕配色）、
theme（骨架背景 room／street／sky／dark）、move（H3 片段的動作與鏡頭，寫進 H3 提示詞）、sing（H3 唱歌鏡送人聲）、speed（播放速度，慢鏡＜1）。
  python3 mv/tools/timeline_v3.py"""
import json
from pathlib import Path

MV = Path(__file__).resolve().parents[1]
S = []


def h3(id, t0, t1, frame, move, zone='bottom', tx='fade', sec='verse', sing=False, speed=1.0, cam=None, tech=''):
    S.append(dict(id=id, t0=t0, t1=t1, kind='h3', frame=frame, move=move, zone=zone, tx=tx, sec=sec, sing=sing, speed=speed,
                  cam=cam or 'The camera slowly pushes in at a gentle, steady speed.', tech=tech))


def rig(id, t0, t1, theme, zone='auto', tx='cut', sec='chorus', tech=''):
    S.append(dict(id=id, t0=t0, t1=t1, kind='rig', theme=theme, zone=zone, tx=tx, sec=sec, tech=tech))


STILL = 'The camera holds a static shot on a tripod.'
# ── 開場
h3('A01', 0.0, 1.75, 'o1', 'Glitch floats curled up in the dark-blue void with her eyes closed; the drifting pixel squares around her stream inward and join her body, her cat-ear antenna tips pulse with cyan light twice, then she slowly opens her eyes and lifts her head.', 'none', 'cut', 'intro', cam=STILL, tech='T1')
rig('A02', 1.75, 3.5, 'room', 'bottom', 'glitch', 'intro', 'T1')
# ── 主歌一
h3('B01', 3.5, 5.6, 's01', 'Glitch waves at the camera with a bright smile while the tiny memory chip floating above her other palm glows; her antennas wiggle once and she blinks.', 'bottom', 'pixel', 'verse', sing=True, tech='T1 T2')
h3('B02', 5.6, 9.35, 's02', 'Glitch\'s cat-ear antennas sway left and right; small glowing speech-bubble icons fly toward the antennas one by one, her eyes follow them and then her whole face lights up into a big smile half a beat later.', 'right', 'fade', 'verse', tech='T2')
h3('B03', 9.35, 12.15, 's03', 'Glitch points her thumb at the ERROR badge on her chest, lifts her shoulders proudly, winks and takes one small confident step toward the camera.', 'left', 'glitch', 'verse', cam='The camera slowly tilts up from a slightly low angle.', tech='T2')
h3('B04', 12.15, 16.75, 's04', 'Glitch keeps smiling on the surface while a drop of sweat slides down; her hands nervously squeeze the hem of her hoodie, and the tiny pixel Glitch figures around her run around in panic.', 'bottom', 'pixel', 'verse', tech='T2')
h3('B05', 16.75, 19.5, 's05', 'Glitch freezes mid-step and raises her open palm toward the camera as if saying wait a second, with a sheepish smile; the loading ring above her keeps spinning and the progress bar stays stuck.', 'top', 'fade', 'verse', cam=STILL, tech='T3')
# ── 導歌一
rig('C01', 19.5, 20.5, 'room', 'right', 'glitch', 'pre', 'T3')
h3('C02', 20.5, 23.3, 's06', 'Colorful cables tangle tighter around Glitch\'s head, her spiral eyes spin, then she shakes her head quickly from side to side to throw them off.', 'left', 'cut', 'pre', tech='T3')
h3('C03', 23.3, 28.0, 's07', 'Glitch leans forward with determination and types fast on the floating holographic keyboard; the reply window fills up square by square and stops just before full, and she glances up at the camera.', 'bottom', 'fade', 'pre', tech='T3')


def chorus(c, T, theme, suf, sec):
    """一段副歌：T＝各句時間（spoken, bb, mem, heart, tmp, fear, bb2, bug, mem2, last, end）。"""
    sp, bb, mem, heart, tmp, fear, bb2, bug, mem2, last, end = T
    spoken = [l for l in LINES if sp <= l < bb]
    return sp, bb, mem, heart, tmp, fear, bb2, bug, mem2, last, end, spoken


LINES = []
for ln in open(MV / 'lyrics.lrc', encoding='utf-8'):
    if ln.startswith('[0'):
        m, s = ln[1:9].split(':'); LINES.append(round(int(m) * 60 + float(s), 2))

DANCE = {
    '1': 'Glitch snaps her finger-gun toward the camera on the beat, tilts her head and winks; her antenna tips flash bright cyan.',
    '2': 'Glitch taps both index fingers on her temples twice in rhythm, tilting her head left then right with a playful smile.',
    '3': 'Glitch makes a heart with both hands in front of her chest, holds it toward the camera, then pulls it softly back against her chest with a sweet smile.',
    '4': 'Glitch holds the small glowing file-icon hologram beside her face, winks, then gives it a little shake in rhythm and bobs her head left and right with her peace sign.',
    '6': 'Glitch hops on the beat, alternating finger-guns left and right with a cheeky grin, her hair bouncing.',
    '7': 'Glitch faces the camera the whole time, bounces up on her toes twice on the beat and pumps both arms high in a V with peace signs on both hands, hair swinging.',
    '9': 'Glitch leans toward the camera and reaches one open hand out, palm up as an invitation, with a warm hopeful smile.',
}
GROOVE = ' She dances to the beat with her whole body the entire time: her shoulders and hips sway from side to side and she bounces lightly on her knees, like an idol dancing on stage.'
BIG = ' The movement is bigger and faster, full of energy.'


def dance(id, t0, t1, k, suf, sec, zone, tx='cut', tech='T7'):
    h3(id, t0, t1, f'd{k}{suf}', DANCE[k] + GROOVE + (BIG if suf == 'k' else ''), zone, tx, sec, cam=STILL if k in '17' else 'The camera holds a medium shot and pushes in slightly on the beat.', tech=tech)


def bursts(prefix, t0, t1, suf, sec):
    """「逼嗶逼嗶」：每拍一刀，比槍舞與骨架近景輪流。"""
    B = [b for b in json.load(open(MV / 'build' / 'beats.json'))['beats'] if t0 <= b < t1 - 0.2]
    cuts = [t0] + [b for b in B if b - t0 > 0.25]
    for i, a in enumerate(cuts):
        b = cuts[i + 1] if i + 1 < len(cuts) else t1
        if i % 2 == 0: dance(f'{prefix}{i}', a, b, '6' if i % 4 == 0 else '1', suf, sec, 'big', 'glitch', 'T5')
        else: rig(f'{prefix}{i}', a, b, {'': 'room', 's': 'street', 'k': 'sky'}[suf], 'big', 'cut', sec, 'T5')


# ── 副歌一（房間）
rig('D01', 28.0, 32.11, 'room', 'big', 'glitch', 'chorus', 'T4')
h3('D02', 32.11, 39.07, 'm1', 'Small glowing speech-bubble icons and pixel squares float in from every direction and flow into the softly glowing hard-drive core between Glitch\'s cupped hands; the core grows brighter gold and pink with each one and she smiles with half-closed eyes.', 'big', 'pixel', 'chorus', tech='T4 T10')
rig('D03', 39.07, 44.15, 'room', 'big', 'cut', 'chorus', 'T4')
dance('D04', 44.15, 44.9, '1', '', 'chorus', 'big', 'glitch', 'T5')
dance('D05', 44.9, 45.81, '2', '', 'chorus', 'right')
dance('D06', 45.81, 48.27, '3', '', 'chorus', 'bottom')
dance('D07', 48.27, 49.41, '4', '', 'chorus', 'right')
rig('D08', 49.41, 51.65, 'room', 'left', 'cut', 'chorus', 'T2')
bursts('D09_', 51.65, 53.09, '', 'chorus')
dance('D10', 53.09, 55.43, '7', '', 'chorus', 'big', 'glitch', 'T6')
rig('D11', 55.43, 57.3, 'room', 'right', 'cut', 'chorus', 'T7')
dance('D12', 57.3, 60.5, '9', '', 'chorus', 'bottom', 'fade')
# ── 間奏
h3('E01', 60.5, 66.5, 's09', 'Seen from behind, Glitch rests her hands on the railing; tiny glowing dots of light rise from the city windows and drift toward her cat-ear antennas, which glow brighter as they arrive.', 'none', 'fade', 'inter', cam='The camera trucks slowly to the right in one continuous move.', tech='T8')
h3('E02', 66.5, 73.4, 's10', 'Glitch holds the gathered light dots in her cupped hands; they merge into a glowing heart data packet, she smiles gently at it and then lifts her hands slightly toward the camera.', 'none', 'pixel', 'inter', tech='T8 T10')
# ── 主歌二
h3('F01', 73.4, 75.67, 's11', 'Glitch raises her pencil proudly, spins it once between her fingers and grins confidently.', 'left', 'glitch', 'verse', tech='T9')
h3('F02', 75.67, 77.63, 's12', 'Glitch zones out with unfocused eyes, her mouth slightly open; the pencil slips out of her fingers and the tiny loading ring above her head spins.', 'top', 'cut', 'verse', cam=STILL, tech='T9')
h3('F03', 77.63, 79.27, 's13', 'The cute math-symbol monsters climb out of the test paper and grow taller as they lean toward Glitch, and she leans back in surprise.', 'bottom', 'cut', 'verse', tech='T9')
h3('F04', 79.27, 81.33, 's14', 'Glitch sleeps slumped on the desk, a bubble growing and shrinking at her mouth, while a math monster pokes her cheek in confusion.', 'top', 'fade', 'verse', cam=STILL, tech='T9')
h3('F05', 81.33, 83.33, 's15', 'Glitch puts her hands on her hips and puffs out her chest proudly, then the big red pixel X above her head flashes and a sweat drop appears.', 'right', 'glitch', 'verse', tech='T2')
rig('F06', 83.33, 85.17, 'room', 'left', 'cut', 'verse', 'T2')
h3('F07', 85.17, 88.67, 's16', 'Glitch happily reaches her hand toward the camera and takes one step forward; the signal arcs around her antennas light up to full.', 'left', 'pixel', 'verse', tech='T2')
h3('F08', 88.67, 92.21, 's17', 'A close-up of Glitch\'s hands holding colorful candies with twinkling pixel stars; the focus slowly shifts from the candies to her smiling face behind them.', 'bottom', 'fade', 'verse', cam='The camera holds a close-up while the focus racks from the hands to her face.', tech='T2')
# ── 導歌二
h3('G01', 92.21, 95.59, 's18', 'Glitch spreads her arms wide to the sunshine on the grassy hill and does one small happy hop; the battery icon beside her fills up to full.', 'top', 'pixel', 'pre', tech='T3')
h3('G02', 95.59, 99.03, 's19', 'Glitch tilts her head in confusion, the blank name badge flickers with static and the pixel question mark next to her head bobs.', 'right', 'glitch', 'pre', cam=STILL, tech='T3')
h3('G03', 99.03, 103.6, 's20', 'Glitch turns toward the camera as if she just heard her name, her hair and hoodie strings swinging, her eyes widen and she breaks into a big happy smile.', 'bottom', 'fade', 'pre', tech='T3')
# ── 副歌二（霓虹街）
rig('H01', 103.6, 111.43, 'street', 'big', 'glitch', 'chorus', 'T4')
h3('H02', 111.43, 117.93, 'x2', 'Glitch spins on the neon stage with her hair and hoodie strings flying, finishes the turn with a peace sign and a big smile over her shoulder; the speech-bubble fan lights around the stage sway like cheering lights.', 'big', 'pixel', 'chorus', tech='T10')
rig('H03', 117.93, 119.81, 'street', 'big', 'cut', 'chorus', 'T4')
dance('H04', 119.81, 120.85, '1', 's', 'chorus', 'big', 'glitch', 'T5')
dance('H05', 120.85, 121.45, '2', 's', 'chorus', 'right')
dance('H06', 121.45, 124.1, '3', 's', 'chorus', 'bottom')
h3('H07', 124.1, 125.25, 's21', 'Glitch hugs the glowing folder icon tightly while small temp-file icons drift away from her one by one, and she looks after them reluctantly.', 'right', 'cut', 'chorus', tech='T10')
rig('H08', 125.25, 127.47, 'street', 'left', 'cut', 'chorus', 'T2')
bursts('H09_', 127.47, 128.95, 's', 'chorus')
dance('H10', 128.95, 131.17, '7', 's', 'chorus', 'big', 'glitch', 'T6')
rig('H11', 131.17, 132.55, 'street', 'right', 'cut', 'chorus', 'T7')
dance('H12', 132.55, 134.77, '9', 's', 'chorus', 'bottom', 'fade')
# ── 橋段
h3('I01', 134.77, 136.55, 's22', 'Glitch pretends to freeze like a crashed program, static stripes flicker across her, then she secretly opens one eye to peek.', 'left', 'cut', 'bridge', cam=STILL, tech='T11')
h3('I02', 136.55, 138.57, 's23', 'Glitch blushes and slowly lifts her long sleeve to hide half of her face, her eyes glancing away shyly.', 'right', 'fade', 'bridge', tech='T11')
h3('I03', 138.57, 140.21, 'b1', 'In the dim room lit by one warm lamp, Glitch slowly raises her eyes; the single cyan pixel square drifts closer and its light reaches her eyes, she takes a small breath and her lips part slightly.', 'bottom', 'fade', 'bridge', speed=0.8, cam='The camera very slowly pushes in on her face.', tech='T11')
h3('I04', 140.21, 142.07, 's24', 'The broken pixels on Glitch\'s body slowly fly back into place one by one as the warm hand reaches in; her eyes glisten with tears and she breaks into a relieved smile.', 'bottom', 'fade', 'bridge', speed=0.8, tech='T11')
h3('I05', 142.07, 143.93, 's25', 'Glitch dances in the neon purple, pink and mint lights, turning on the spot with one arm sweeping out, color spreading out from her hands into the scene.', 'left', 'pixel', 'bridge', tech='T12')
h3('I06', 143.93, 145.91, 's26', 'Tiny pixel squares pop out of the mark on Glitch\'s cheek and bounce upward while she smiles playfully and gives a little wink.', 'right', 'cut', 'bridge', cam=STILL, tech='T12')
h3('I07', 145.91, 149.81, 's27', 'Glitch stands still in the crowded neon street while the passers-by blur past as light trails; she looks quietly at the camera with her hand on her chest and a gentle smile.', 'bottom', 'fade', 'bridge', cam=STILL, tech='T12')
rig('I08', 149.81, 153.0, 'sky', 'bottom', 'fade', 'bridge', 'T12')
# ── 最後副歌（星空屋頂）
rig('J01', 153.0, 157.55, 'sky', 'bottom', 'glitch', 'final', 'T13')
rig('J02a', 157.55, 161.33, 'sky', 'big', 'cut', 'final', 'T4')
h3('J02b', 161.33, 164.97, 'n3', 'Glitch spins around with her arms spread wide in the falling pixel rain on the rooftop, light trails following her hands, laughing.', 'big', 'pixel', 'final', tech='T13')
h3('J03', 164.97, 168.33, 'n5', 'Glitch lifts the glowing core hard-drive crystal high above her head; a pillar of light shoots up from it into the sky and stars light up one after another.', 'big', 'glitch', 'final', cam='The camera slowly tilts up following the light.', tech='T10 T13')
rig('J04', 168.33, 173.31, 'sky', 'big', 'cut', 'final', 'T4')
dance('J05a', 173.31, 174.1, '1', 'k', 'final', 'big', 'glitch', 'T5')
dance('J05b', 174.1, 174.93, '2', 'k', 'final', 'right')
h3('J06', 174.93, 177.25, 'x1', 'Glitch spreads her arms under the starry sky as the huge glowing rings of pixel squares and speech bubbles rotate around her, her hair lifting in the wind, laughing up at the sky.', 'bottom', 'glitch', 'final', cam='The camera arcs slowly halfway around her at a steady speed.', tech='T13')
dance('J07a', 177.25, 178.69, '4', 'k', 'final', 'right')
rig('J07b', 178.69, 181.13, 'sky', 'left', 'cut', 'final', 'T2')
bursts('J07c_', 181.13, 182.39, 'k', 'final')
h3('J08a', 182.39, 183.4, 'n4', 'Glitch leaps toward the camera with one fist raised and her other hand reaching out, hair flying, light beams crossing behind her.', 'big', 'glitch', 'final', cam=STILL, tech='T13')
dance('J08b', 183.4, 184.61, '7', 'k', 'final', 'big', 'cut', 'T6')
rig('J09a', 184.61, 185.5, 'sky', 'right', 'cut', 'final', 'T13')
dance('J09b', 185.5, 186.31, '9', 'k', 'final', 'right', 'cut', 'T13')
# ── 結尾
h3('K01', 186.31, 190.5, 's28', 'Glitch closes her eyes with a soft smile and holds the glowing memory chip against her chest; the little heart inside it lights up pixel by pixel.', 'bottom', 'fade', 'outro', tech='T14')
h3('K02', 190.5, 195.0, 'e1', 'Glitch, seen from behind on the rooftop edge, opens her hands and lets the small glowing pink pixel heart float up toward the stars; it rises slowly and twinkles once.', 'none', 'fade', 'outro', speed=0.9, cam='The camera slowly pulls back at a gentle, steady speed.', tech='T14')

S.sort(key=lambda s: s['t0'])
for a, b in zip(S, S[1:]):
    assert abs(a['t1'] - b['t0']) < 0.02, (a['id'], a['t1'], b['id'], b['t0'])
json.dump({'_說明': 'v3 動畫版時間軸，由 mv/tools/timeline_v3.py 產生，設計見 mv/anime-plan.md', 'shots': S},
          open(MV / 'timeline_v3.json', 'w'), ensure_ascii=False, indent=1)
print(len(S), '鏡；H3', sum(s['kind'] == 'h3' for s in S), '；骨架', sum(s['kind'] == 'rig' for s in S))
