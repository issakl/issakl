"""Draw the contribution calendar and animate an alien following its active days."""
from datetime import timedelta


def snake_chart(days, start):
    cells = {(i // 7, i % 7): count for i, count in enumerate(days)}
    active = {cell for cell, count in cells.items() if count}
    route = [(-1, 3)]
    visits = {}
    while active:
        x, y = route[-1]
        goal_x, goal_y = min(active, key=lambda p: (abs(p[0]-x) + abs(p[1]-y), p))
        while (x, y) != (goal_x, goal_y):
            if x != goal_x:
                x += 1 if x < goal_x else -1
            else:
                y += 1 if y < goal_y else -1
            route.append((x, y))
            if (x, y) in active:
                visits[x, y] = len(route) - 1
                active.remove((x, y))
    x, y = route[-1]
    route.extend((col, y) for col in range(x+1, 53))
    # Pause off the grid so all segments clear the final cell before resetting.
    route.extend([route[-1]] * 10)
    steps = len(route) - 1
    duration = max(10, steps * .13)
    styles = ['@keyframes travel{']
    for i, (x, y) in enumerate(route):
        styles.append(f'{100*i/steps:.4f}%{{transform:translate({50+18*x}px,{85+18*y}px)}}')
    styles.append(f'}}.segment{{animation:travel {duration:.3f}s linear infinite}}')
    grid = []
    peak = max(days)
    for (x, y), count in cells.items():
        color = '#202b46'
        anim = ''
        if count:
            color = ['#48609d', '#9775cf', '#f58bbd', '#ffcc84'][min(3, (count-1)*4//peak)]
            t = visits[x, y]
            styles.append(f'@keyframes eat{t}{{0%{{opacity:1}}{100*t/steps:.4f}%,100%{{opacity:0}}}}'
                          f'.bite{t}{{animation:eat{t} {duration:.3f}s steps(1,end) infinite}}')
            anim = f' class="bite{t}"'
        date = start + timedelta(days=x*7+y)
        grid.append(f'<rect{anim} x="{44+18*x}" y="{79+18*y}" width="12" height="12" rx="3" '
                    f'fill="{color}"><title>{date}: {count} contributions</title></rect>')
    styles.append('@media(prefers-reduced-motion:reduce){.segment,rect[class]{animation:none}.segment{display:none}}')
    body = []
    for i in reversed(range(6)):
        delay = i * duration / steps
        size = 6 - i*.65
        shape = (f'<circle r="{size}" fill="#55f6ed"/>' if i else
                 '<path d="M-9-5 -5-9 5-9 9-5 8 2 2 8H-2L-8 2Z" fill="#9affc7"/>'
                 '<path d="m-6-4 5 2v3l-4-1zm12 0-5 2v3l4-1z" fill="#111631"/>')
        body.append(f'<g class="segment" style="animation-delay:{delay:.3f}s" '
                    f'transform="translate(32 139)">{shape}</g>')
    labels = ''.join(f'<text x="{50+18*x}" y="67">{(start+timedelta(weeks=x)):%b}</text>'
                     for x in range(0, 52, 5))
    return ('<style>'+''.join(styles)+'</style>'
            '<rect width="1000" height="222" rx="12" fill="#0b1027"/>'
            '<path d="M29 28h10m-5-5v10M959 27h8m-4-4v8" stroke="#ff78be"/>'
            '<g font-family="monospace"><text x="50" y="36" font-size="24" font-weight="bold" '
            'fill="#a0ffe0">Alien contribution snake</text>'
            f'<text x="947" y="35" text-anchor="end" fill="#b0bddf" font-size="16">'
            f'{start:%d %b %Y} – {start+timedelta(days=len(days)-1):%d %b %Y}</text>'
            '<g fill="#aebad7" font-size="13">'+labels+'</g></g>'+''.join(grid+body))
