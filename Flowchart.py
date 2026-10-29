from pathlib import Path
from html import escape
from math import hypot, atan2, cos, sin, pi
from PIL import Image, ImageDraw, ImageFont

OUT = Path('/home/sang/.codex/visualizations/2026/10/28/01a18066-100b-7763-9591-c61332eceded')
W, H = 2400, 5180
BG, INK, LINE, BORDER = '#ffffff', '#20242b', '#515861', '#858b93'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
canvas = Image.new('RGB', (W, H), BG)
draw = ImageDraw.Draw(canvas)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
       '<title id="title">Sơ đồ Simulation-First với bốn khung yêu cầu — bản giãn rộng</title>',
       '<desc id="desc">Giữ nguyên 15 nút và 17 cạnh của sơ đồ Mermaid do người dùng cung cấp. Yêu cầu 1 bao ngoài yêu cầu 2, 3, 4. Luồng chính nằm giữa, truth bên phải và hai vòng phản hồi bên trái.</desc>',
       f'<rect width="{W}" height="{H}" fill="{BG}"/>']
checks = []

def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)

def dashline(points, fill=LINE, width=3, dash=None):
    if not dash:
        draw.line(points, fill=fill, width=width, joint='curve')
        return
    on, off = dash
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        distance = hypot(x2-x1, y2-y1)
        if not distance:
            continue
        pos = 0
        while pos < distance:
            end = min(distance, pos+on)
            draw.line([(x1+(x2-x1)*pos/distance, y1+(y2-y1)*pos/distance),
                       (x1+(x2-x1)*end/distance, y1+(y2-y1)*end/distance)], fill=fill, width=width)
            pos += on+off

def rect(x, y, w, h, radius=14, dash=None, width=2, fill=BG):
    dashattr = f' stroke-dasharray="{dash[0]} {dash[1]}"' if dash else ''
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{BORDER}" stroke-width="{width}"{dashattr}/>')
    if dash:
        # Dashed structural frames are square in both exports.
        dashline([(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)], BORDER, width, dash)
    else:
        draw.rounded_rectangle((x,y,x+w,y+h), radius=radius, fill=fill, outline=BORDER, width=width)

def textlines(lines, x, y, size=30, lineheight=43, bold=False, anchor='middle', bg=False):
    f = font(size, bold)
    lengths = [draw.textlength(line, font=f) for line in lines]
    if bg:
        mw = max(lengths, default=0)
        xx = x-mw/2-14 if anchor == 'middle' else x-14
        yy = y-size-9
        hh = (len(lines)-1)*lineheight+size+23
        draw.rectangle((xx, yy, xx+mw+28, yy+hh), fill=BG)
        svg.append(f'<rect x="{xx}" y="{yy}" width="{mw+28}" height="{hh}" fill="{BG}"/>')
    for i, line in enumerate(lines):
        baseline = y+i*lineheight
        draw.text((x,baseline), line, font=f, fill=INK, anchor='ms' if anchor=='middle' else 'ls')
        svg.append(f'<text x="{x}" y="{baseline}" text-anchor="{anchor}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{INK}">{escape(line)}</text>')
    return lengths

def arrow(points, dashed=False):
    dash = (10,8) if dashed else None
    dashattr = ' stroke-dasharray="10 8"' if dashed else ''
    svg.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in points)}" fill="none" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"{dashattr}/>')
    dashline(points, LINE, 3, dash)
    x,y = points[-1]
    prev = next(p for p in reversed(points[:-1]) if p != (x,y))
    angle = atan2(y-prev[1], x-prev[0])
    tip = [(x,y),(x-17*cos(angle-pi/7), y-17*sin(angle-pi/7)),(x-17*cos(angle+pi/7), y-17*sin(angle+pi/7))]
    draw.polygon(tip, fill=LINE)
    svg.append(f'<polygon points="{" ".join(f"{px},{py}" for px,py in tip)}" fill="{LINE}"/>')

nodes = {
 'A': (720,280,900,180,['1. Xác định tín hiệu cần giữ','và tiêu chí đánh giá','(hỗ trợ, sai số dừng/động, loại nhầm)']),
 'B': (720,740,900,220,['2. simulate() / simulate_ext()','Tạo điện áp mô phỏng kèm nhiễu,','rung/trôi, ánh sáng, nhiệt (seed tường minh)']),
 'T': (1790,720,390,280,['Truth tách riêng','(I_signal_mv,','nhãn scenario)','Không đưa vào','process_records()']),
 'C1': (720,1340,900,210,['3a. physical_gate()','Trừ nền 3 pha','(dark_pre/on/dark_post)','→ I_raw']),
 'K1': (230,1340,380,210,['Ngưỡng kênh','(channels.*)','weak_min, saturation,','dark_excess/drift']),
 'C2': (720,1680,900,230,['3b. Bù nhiệt có điều kiện','(compensation_enabled, mặc định TẮT)','I_input = I_raw/(1+α·ΔT)']),
 'C3': (720,2040,900,230,['3c. detect_group() — Hampel','Đánh mask ngoại lai theo kênh','(giữ raw, không thay giá trị)']),
 'C4': (720,2400,900,180,['3d. filter_segments()','MA3 mặc định, trên đoạn liên tục','đủ cửa sổ']),
 'K2': (230,2910,380,250,['Ngưỡng cụm','(group_qc.*)','min_valid,','max_reject_fraction,','max_cv_percent,','max_trend_fraction']),
 'Q': (720,2920,900,220,['summarize_group()','QC trên dữ liệu CHƯA làm mượt','(n_valid, CV, trend, coverage)']),
 'O': (720,3280,900,180,['ACCEPTED → clean_dataset.csv','REMEASURE → rejected_log.csv','(kèm cờ/lý do)']),
 'D': (720,3640,900,230,['4. So sánh ứng viên','compare_filters.py / research.py','RMSE trên hỗ trợ chung, TPR/FPR, Wilson CI']),
 'E': (720,4010,900,190,['5. Chọn & đóng băng ứng viên','trên tập development','(seed cố định trước khi xem validation)']),
 'F': (720,4330,900,190,['6. Đánh giá trên seed validation','độc lập, KHÔNG chọn lại','(EVALUATION_ONLY_NO_RESELECTION)']),
 'G': (600,4860,1140,240,['7. Giai đoạn tiếp theo (CHƯA TRIỂN KHAI)','Firmware/logger thu thật → cùng pipeline','→ characterize() nhiệt/quang → xác nhận thiết bị'])
}

# Structural frames and their labels. Long group labels are split, not shortened.
rect(70,60,2260,4550, radius=0, dash=(16,10), width=4)
textlines(['YÊU CẦU 1 — Tìm hiểu, đánh giá và chốt thuật toán phù hợp','(SIMULATION_ONLY)'],120,125,size=34,lineheight=52,bold=True,anchor='start')
frames = [
 (180,560,2040,500,['YÊU CẦU 2','Mô phỏng dữ liệu sau thu nhận bằng Python']),
 (180,1160,1540,1480,['YÊU CẦU 3','Tiền xử lý và lọc nhiễu bằng Python']),
 (180,2740,1540,780,['YÊU CẦU 4','Đặt điều kiện giữ, loại và đo lại'])
]
for x,y,w,h,labels in frames:
    rect(x,y,w,h,radius=0,dash=(12,8),width=3)
    textlines([labels[0]], x+42,y+53,size=30,bold=True,anchor='start')
    textlines([labels[1]], x+42,y+99,size=29,anchor='start')

# All 17 edges from the supplied Mermaid, with separate feedback corridors.
edges = [
 ('A','B',[(1170,460),(1170,740)],False),
 ('B','C1',[(1170,960),(1170,1340)],False),
 ('B','T',[(1620,850),(1790,850)],False),
 ('K1','C1',[(610,1445),(720,1445)],True),
 ('C1','C2',[(1170,1550),(1170,1680)],False),
 ('C2','C3',[(1170,1910),(1170,2040)],False),
 ('C3','C4',[(1170,2270),(1170,2400)],False),
 ('C4','Q',[(1170,2580),(1170,2920)],False),
 ('K2','Q',[(610,3030),(720,3030)],True),
 ('Q','O',[(1170,3140),(1170,3280)],False),
 ('O','D',[(1170,3460),(1170,3640)],False),
 ('T','D',[(1985,1000),(1985,3755),(1620,3755)],False),
 ('D','A',[(720,3755),(115,3755),(115,340),(720,340)],False),
 ('D','E',[(1170,3870),(1170,4010)],False),
 ('E','F',[(1170,4200),(1170,4330)],False),
 ('F','A',[(720,4425),(145,4425),(145,405),(720,405)],False),
 ('F','G',[(1170,4520),(1170,4860)],False)
]
for source,target,points,dashed in edges:
    arrow(points,dashed)

for name,(x,y,w,h,lines) in nodes.items():
    special = name in {'C2','G'}
    rect(x,y,w,h,radius=0 if special else 14,dash=(8,6) if special else None,width=2)
    size = 26 if name in {'T','K1','K2'} else 30
    lineheight = 37 if size == 26 else 43
    baseline = y+(h-(len(lines)-1)*lineheight)/2+size*0.35
    lengths = textlines(lines,x+w/2,baseline,size,lineheight)
    checks.append((name, max(lengths), w-40))

textlines(['Cần điều chỉnh','tiêu chí/ứng viên'],420,3698,size=25,lineheight=35,bg=True)
textlines(['Có ứng viên đạt ràng buộc'],1455,3945,size=25,lineheight=35,bg=True)
textlines(['Không đạt trên validation'],420,4386,size=25,lineheight=35,bg=True)
textlines(['Đạt tiêu chí trên dữ liệu mô phỏng','(chưa là xác nhận thiết bị)'],1515,4720,size=25,lineheight=35,bg=True)

svg.append('</svg>')
for name,used,available in checks:
    if used > available:
        raise ValueError(f'Text overflow in {name}: {used:.1f}px > {available}px')
assert len(nodes) == 15
assert len(edges) == 17
(OUT/'simulation-first-expanded.svg').write_text('\n'.join(svg),encoding='utf-8')
canvas.save(OUT/'simulation-first-expanded.png',optimize=True)
preview = canvas.copy()
preview.thumbnail((1200,2590))
preview.save('/tmp/simulation-first-expanded-preview.png')
print(f'Created {W}×{H}px PNG and scalable SVG; {len(nodes)} nodes, {len(edges)} edges; all text fits.')
