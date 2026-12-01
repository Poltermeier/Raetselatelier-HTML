const INK = "#264b41";
const GREEN = "#77a48a";
const MINT = "#bed7c0";
const PAPER = "#fffdf3";
const GOLD = "#e7b961";
const RED = "#c9775c";
const BLUE = "#83a9bf";
const PLUM = "#8b819f";
const colors = [GREEN, GOLD, BLUE, RED, PLUM, MINT];

export function preview(puzzle, large = false) {
    const canvas = document.createElement("canvas");
    const scale = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = 360 * scale;
    canvas.height = 174 * scale;
    canvas.setAttribute("aria-hidden", "true");
    const c = canvas.getContext("2d");
    c.scale(scale, scale);
    const art = puzzle.art;
    const variant = [...puzzle.id].reduce((total, ch) => (total * 31 + ch.charCodeAt(0)) >>> 0, 0);
    const base = ["#e6ecdf", "#eae9d9", "#eee6d6", "#e1e9e9", "#e9e3eb"][variant % 5];
    c.fillStyle = base;
    c.fillRect(0, 0, 360, 174);
    c.fillStyle = "#38554924";
    for (let x = 7; x < 360; x += 10) for (let y = 7; y < 174; y += 10) c.fillRect(x, y, 1, 1);
    c.translate(180, 87);
    const zoom = large ? 1.16 : 1;
    c.scale(zoom, zoom);
    c.lineJoin = "round";
    c.lineCap = "round";

    function shape(points, fill, stroke = INK, width = 2) {
        c.beginPath();
        points.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
        c.closePath();
        c.fillStyle = fill; c.fill();
        if (stroke) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(); }
    }

    function rect(x, y, w, h, fill = PAPER, stroke = INK, radius = 4) {
        c.beginPath();
        c.roundRect(x, y, w, h, radius);
        c.fillStyle = fill; c.fill();
        if (stroke) { c.strokeStyle = stroke; c.lineWidth = 1.45; c.stroke(); }
    }

    function line(points, stroke = INK, width = 2.5) {
        c.beginPath();
        points.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
        c.strokeStyle = stroke; c.lineWidth = width; c.stroke();
    }

    function dot(x, y, r, color = GREEN, stroke = INK) {
        c.beginPath();
        c.arc(x, y, r, 0, Math.PI * 2);
        c.fillStyle = color; c.fill();
        if (stroke) { c.strokeStyle = stroke; c.lineWidth = 1.6; c.stroke(); }
    }

    function label(value, x, y, size = 20, color = INK, serif = false) {
        c.font = `700 ${size}px ${serif ? "Georgia" : "system-ui, sans-serif"}`;
        c.textAlign = "center"; c.textBaseline = "middle"; c.fillStyle = color;
        c.fillText(value, x, y);
    }

    function grid(cols, rows, step, cell, yOffset = 0) {
        const left = -cols * step / 2, top = -rows * step / 2 + yOffset;
        for (let r = 0; r < rows; r++) for (let col = 0; col < cols; col++) {
            cell(left + col * step, top + r * step, step, r, col);
        }
    }

    function icon(kind, x, y, size, fill) {
        if (kind === 0) dot(x, y, size / 2, fill);
        else if (kind === 1) rect(x - size / 2, y - size / 2, size, size, fill, INK, 3);
        else {
            const count = kind === 2 ? 3 : kind === 3 ? 4 : 10;
            const points = Array.from({ length: count }, (_, i) => {
                const angle = 2 * Math.PI * i / count - Math.PI / 2;
                const radius = kind === 4 && i % 2 ? size * .25 : size * .59;
                return [x + radius * Math.cos(angle), y + radius * Math.sin(angle)];
            });
            shape(points, fill);
        }
    }

    switch (art) {
    case "people": {
        const caseFile = puzzle.id === "ermittlungsakte";
        const cols = caseFile ? 4 : 5;
        const step = 26, top = -(5 * step) / 2 + 5;
        grid(cols, 5, step, (x, y, s, r, col) => {
            const resolved = (r * 3 + col + variant) % 4 === 1;
            rect(x + 1, y + 1, s - 2, s - 2, resolved ? MINT : PAPER, INK, 4);
            dot(x + 13, y + 8.5, 3.2, INK, null);
            shape([[x + 6, y + 20], [x + 10, y + 14], [x + 16, y + 14], [x + 20, y + 20]], INK, null);
            if (caseFile && r === 0) label("ABCD"[col], x + s / 2, top - 8, 10);
            if (caseFile && col === 0) label(r + 1, x - 9, y + s / 2, 10);
        }, 5);
        break;
    }
    case "mini":
        grid(3, 3, 37, (x, y, s, row, col) => {
            const digit = [[6, null, 9], [null, null, null], [3, null, 4]][row][col];
            rect(x, y, s, s, digit ? MINT : PAPER, "#8da293", 0);
            if (digit) label(digit, x + s / 2, y + s / 2, 17);
        });
        for (const [x, y, value] of [[-18.5, -18.5, 20], [18.5, -18.5, 19], [-18.5, 18.5, 18], [18.5, 18.5, 15]]) {
            rect(x - 8, y - 8, 16, 16, "#c8dde3", INK, 1);
            label(value, x, y, 10);
        }
        break;
    case "maze":
    case "mirror":
        if (puzzle.id === "quoridor") {
            grid(7, 7, 17, (x, y, s, r, col) => {
                rect(x+1,y+1,s-2,s-2,r === 0 || r === 6 ? MINT : PAPER, "#8da293", 1);
                if (r === 0 && col === 3 || r === 6 && col === 3) dot(x+8.5,y+8.5,6,r === 0 ? GOLD : BLUE);
            });
            line([[-35,-26],[-1,-26]], "#9a6348", 5);
            line([[26,-9],[26,25]], "#9a6348", 5);
            line([[-26,27],[8,27]], "#9a6348", 5);
            break;
        }
        for (const offset of art === "mirror" ? [-64, 64] : [0]) {
            c.save(); c.translate(offset, 0); c.scale(art === "mirror" ? .51 : 1, art === "mirror" ? .75 : 1);
            rect(-113, -52, 226, 104, PAPER, INK, 4);
            for (let x = -76; x <= 77; x += 38) line([[x, -51], [x, 51]], "#ccd9cc", 1);
            for (let y = -26; y <= 26; y += 26) line([[-112, y], [112, y]], "#ccd9cc", 1);
            line([[-76, -52], [-76, -2], [-35, -2], [-35, 29], [5, 29], [5, -26], [56, -26], [56, 52]], INK, 5);
            line([[-111, 28], [-76, 28]], INK, 5);
            line([[55, -26], [89, -26], [89, 11], [112, 11]], INK, 5);
            dot(offset > 0 ? 95 : -94, -37, 10, GREEN);
            dot(offset > 0 ? -94 : 94, 37, 10, GOLD);
            if (puzzle.id === "minotaurus-labyrinth") {
                dot(27, 8, 10, RED);
                shape([[18,4],[12,-5],[22,-2],[27,1],[32,-2],[42,-5],[36,4]], GOLD);
            } else if (puzzle.id === "pfeil-labyrinth") {
                [[-53,13,"↓"],[-16,40,"→"],[31,39,"↑"],[32,-36,"→"]].forEach(([x,y,a]) => label(a,x,y,17,GREEN));
            }
            c.restore();
        }
        if (art === "mirror") line([[0, -49], [0, 49]], "#849a87", 2);
        break;
    case "sudoku": {
        const size = 6, s = 21;
        grid(size, size, s, (x, y, n, row, col) => {
            const group = Math.floor(row / 2) + Math.floor(col / (size / 2));
            const shown = (row * size + col * 3 + row * col + variant) % 7 < 3;
            rect(x, y, n, n, group % 2 ? MINT : PAPER, "#8da293", 0);
            if (shown) label((row * (size / 2) + Math.floor(row / 2) + col) % size + 1, x + n / 2, y + n / 2, 15);
        });
        rect(-size * s / 2, -size * s / 2, size * s, size * s, "transparent", INK, 0);
        if (puzzle.id.includes("kreuz") || puzzle.id.includes("tuer")) {
            const e = size * s / 2; line([[-e, -e], [e, e]], "#457f9855", 4); line([[e, -e], [-e, e]], "#457f9855", 4);
        }
        if (puzzle.id.includes("kropki") || puzzle.id.includes("perlen")) dot(0, -s / 2, 4, PAPER);
        if (puzzle.id === "kakuro-sudoku") {
            for (const row of [0, 3]) {
                const y = (row - 3) * s;
                rect(-84, y, 21, 21, INK, null, 0);
                label(row ? "14" : "9", -74, y+10, 10, PAPER);
            }
        } else if (puzzle.id === "rinjin-sudoku") {
            line([[-42,-42],[-21,-42],[-21,0],[-42,0],[-42,-42]], GOLD, 4);
        }
        break;
    }
    case "wordle":
    case "letters":
    case "groups": {
        const wordle = art === "wordle", groups = art === "groups";
        const letters = wordle ? "LAMPEKARTE" : groups ? "♧♢♤♡✷●▲■◆★✚✿○▰▿✦" : "UKRMGQJYE";
        grid(groups ? 4 : 5, groups ? 4 : 3, groups ? 31 : 35, (x, y, s, r, col) => {
            const i = r * (groups ? 4 : 5) + col;
            const color = wordle ? [MINT, GOLD, "#dce1d8", "#dce1d8", GOLD, GREEN, GOLD, MINT, GREEN, GREEN][i] :
                groups ? [MINT, GOLD, BLUE, PAPER][(r + col * 3) % 4] : PAPER;
            rect(x + 2, y + 2, s - 4, s - 4, color || PAPER, "#7b9b84", 4);
            if (letters[i]) label(letters[i], x + s / 2, y + s / 2, groups ? 16 : 19);
        });
        break;
    }
    case "bridges":
        line([[-97, -39], [0, -39], [0, 40], [97, 40]], GREEN, 4);
        line([[-97, -33], [0, -33]], GREEN, 3);
        line([[-97, -38], [-97, 40], [0, 40]], "#a7bd9f", 3);
        [[-97,-38,3],[0,-38,3],[-97,40,2],[0,40,3],[97,40,1]].forEach(([x,y,n]) => { dot(x,y,17,MINT); label(n,x,y,18); });
        break;
    case "picture":
    case "nonogram":
        grid(8, 8, 14, (x, y, s, row, col) => {
            const sailboat = ["...#....","...##...","...###..","..####..","...#....","########",".######.","..####.."];
            const flower = ["..#..#..",".######.","..####..","...##...","...##...","...###..","..###...","...##..."];
            rect(x, y, s, s, (art === "picture" ? sailboat : flower)[row][col] === "#" ? GREEN : PAPER, "#8da293", 0);
            if (row === 0 && col % 2 === 0) label(1 + col % 3, x + 7, y - 10, 10);
            if (col === 0) label(2 + row % 4, x - 13, y + 7, 10);
        });
        break;
    case "chess":
    case "reversi":
        grid(6, 6, 21, (x, y, s, r, col) => {
            rect(x, y, s, s, (r + col) % 2 ? GREEN : PAPER, art === "reversi" ? INK : null, 0);
            const pieces = art === "reversi" ? ["●","●","●","●","●","●"] : puzzle.id === "schachaufstellung" ?
                ["0","♕","1","2","♘","0"] : puzzle.id === "amazons" ?
                ["♕","♛","×","×","♛","♕"] : ["♜","♞","♛","♙","♘","♔"];
            const n = [[0, 2], [1, 4], [2, 3], [3, 2], [4, 1], [5, 4]].findIndex(([row, column]) => row === r && column === col);
            if (n >= 0) label(pieces[n], x + s / 2, y + s / 2 + 1, 20, n >= 3 ? "#fffdee" : INK, true);
        });
        if (puzzle.id === "schachraetsel") { line([[-31, 31], [29, -26]], "#d49248", 6); shape([[40,-36],[25,-32],[33,-21]], GOLD); }
        if (puzzle.id === "schach-labyrinth") {
            line([[-53,53],[-10,11],[32,-32]], "#ca8d45", 3);
            label("⚑",53,-52,17);
        }
        break;
    case "four":
        rect(-95, -60, 190, 120, "#405f68", INK, 8);
        grid(7, 5, 23, (x, y, s, r, col) => {
            const piece = r + ((variant + col * 3) % 4) > 4;
            dot(x + s / 2, y + s / 2, 8, piece ? (r + col) % 2 ? GOLD : BLUE : PAPER, null);
        });
        break;
    case "cards":
        if (puzzle.id === "freecell") {
            for (let col = 0; col < 8; col++) {
                const x = (col - 4) * 29;
                rect(x,-49,25,26,col < 4 ? "transparent" : MINT, INK, 4);
                for (let level = 0; level < 3; level++) {
                    rect(x,-10+14*level,25,36,PAPER,INK,4);
                    label(["A","2","7","J","Q","K"][(col+level)%6],x+12,-2+14*level,11,col%2 ? RED : INK);
                }
            }
            break;
        }
        for (let i = 0; i < 5; i++) {
            c.save();
            c.translate((i - 2) * 31, 4 + Math.abs(i - 2) * 6);
            c.rotate((i - 2) * .145);
            rect(-29, -44, 58, 88, PAPER, INK, 6);
            label(["6", "A", "Q", "2", "J"][(i + variant) % 5], -18, -30, 15, i % 2 ? RED : INK);
            label(["♣", "♥", "♠", "♦", "♣"][i], 0, 1, 33, i % 2 ? RED : INK, true);
            c.restore();
        }
        break;
    case "tiles":
        grid(6, 3, 32, (x, y, s, r, col) => {
            rect(x + 1, y + 5, 29, 32, "#a9b79e", INK, 4);
            rect(x + 1, y, 29, 30, PAPER, INK, 4);
            label(["●", "Ⅲ", "東", "中", "◇"][(r * 3 + col) % 5], x + 15, y + 14, 17, [INK, RED, "#516b8a"][col % 3]);
        });
        rect(-22, -21, 33, 36, MINT, INK, 4); label("發", -5, -3, 19);
        break;
    case "rings":
    case "bee": {
        const count = 8;
        const word = puzzle.id === "wortring" ? "EHUNDESE" : art === "bee" ? "LTELIOGS" : "12345678";
        if (art === "bee" || puzzle.id === "windrose") {
            if (art === "bee") icon(4,0,0,28,GOLD);
            else dot(0,0,14,GOLD);
            label(art === "bee" ? "V" : "2", 0, 0, 19);
        }
        if (art === "rings" && puzzle.id === "harakiri") {
            dot(0,0,43,"transparent","#a6bda8");
            dot(0,0,26,"transparent","#a6bda8");
            for (let i = 0; i < 8; i++) {
                const a = i * Math.PI / 4;
                line([[0,0],[Math.cos(a)*60,Math.sin(a)*60]], GREEN, 1.6);
                dot(Math.cos(a)*41, Math.sin(a)*41, 5, PAPER);
            }
        }
        for (let i = 0; i < count; i++) {
            const a = (i - 2) * 2 * Math.PI / count, radius = art === "bee" ? 46 : 54;
            const x = Math.cos(a) * radius, y = Math.sin(a) * radius;
            dot(x, y, art === "bee" ? 15 : 13, puzzle.id === "windrose" ? PAPER : i % 2 ? PAPER : MINT);
            label(word[i], x, y, 16);
        }
        break;
    }
    case "patterns":
    case "shapes":
        grid(art === "shapes" ? 4 : 3, 3, 39, (x, y, s, r, col) => {
            rect(x + 3, y + 3, s - 6, s - 6, PAPER);
            if (r === 2 && col === 2 && art !== "shapes") label("?", x + 19, y + 19, 20, "#688375");
            else icon((r + col + variant) % 5, x + 19, y + 19, 13 + r * 2, colors[col]);
        });
        break;
    case "sequence":
        if (puzzle.id === "farbfolge") {
            dot(0, 0, 59, INK);
            for (let i = 0; i < 4; i++) {
                c.beginPath(); c.moveTo(0, 0);
                c.arc(0, 0, 51, i * Math.PI / 2 + .048, (i + 1) * Math.PI / 2 - .048);
                c.fillStyle = [BLUE, GOLD, GREEN, RED][i]; c.fill();
            }
            dot(0, 0, 16, INK);
        } else grid(3, 3, 39, (x, y, s, r, col) => rect(x + 2, y + 2, s - 4, s - 4, colors[(r * 3 + col) % 6], INK, 7));
        break;
    case "symbols":
        for (const center of [-59, 59]) {
            dot(center, 0, 50, PAPER);
            [[0, 1, GOLD], [31, 10, BLUE], [-27, -17, RED], [14, -30, GREEN], [-10, 29, PLUM]].forEach(([x, y, fill], i) => {
                icon(center > 0 && i < 2 ? i + 2 : i, center + x, y, i === 0 ? 21 : 15, fill);
            });
        }
        break;
    case "hex":
        for (let r = 0; r < 5; r++) for (let col = 0; col < 6; col++) {
            const x = (col - 2.5) * 25 + (r - 2) * 12.5, y = (r - 2) * 21;
            const points = Array.from({ length: 6 }, (_, a) => [x + Math.sin(a * Math.PI / 3) * 14, y + Math.cos(a * Math.PI / 3) * 14]);
            shape(points, (col + r) % 5 === 1 ? GREEN : col % 4 === r ? GOLD : PAPER, INK, 1.4);
            if (puzzle.id === "bienensudoku" && (col + r * 3) % 4 === 1) label((r + col) % 6 + 1, x, y, 12);
        }
        break;
    case "balance":
        line([[-97, 4], [97, -24]], INK, 4);
        shape([[0, -8], [-15, 35], [15, 35]], GOLD);
        for (const [x, y] of [[-94, 3], [94, -24]]) {
            line([[x, y], [x - 26, y + 32], [x + 26, y + 32], [x, y]], INK, 2);
            icon(x < 0 ? 0 : 1, x - 9, y + 20, 12, x < 0 ? BLUE : GREEN);
            if (x < 0) icon(0, x + 9, y + 20, 12, BLUE);
            else rect(x + 2, y + 13, 14, 13, GOLD);
        }
        break;
    case "cube":
        [[-2,0],[-1,0],[0,0],[1,0],[-1,-1],[-1,1]].forEach(([x,y],i) => {
            rect(x*25-35, y*25-13, 25, 25, colors[i], INK, 0); label("ABCDEF"[i], x*25-22, y*25, 13);
        });
        shape([[70,-37],[101,-20],[70,-3],[39,-20]], MINT);
        shape([[39,-20],[70,-3],[70,32],[39,13]], GREEN);
        shape([[70,-3],[101,-20],[101,13],[70,32]], GOLD);
        break;
    case "equation":
    case "machine":
        if (art === "machine") {
            rect(-110,-28,49,56,PAPER); label("2, 3",-86,0,17);
            label("→",-49,0,20);
            rect(-36,-41,72,82,MINT); label("?",0,0,37);
            label("→",49,0,20); rect(62,-28,49,56,PAPER); label("7",87,0,20);
        } else {
            const equations = {
                "friedman-zahlen":"−1 + 2⁷ = 127", "gemeinsamer-teiler":"42  ·  66  ·  90",
                "zahlenaussage":"( x + 1 ) ÷ 2 = 4", "fehlende-zahl":"□ + □ ÷ 2 = 9",
                "streichholzraetsel":"8 − 3 = 5", "vier-zahlen-ein-ziel":"2   3   4   5   →   24",
                "logic-equations":"● + ● = 10", "von-1-bis-9":"1  2  3  4  5  6  7  8  9",
            };
            rect(-124,-42,248,84,PAPER,INK,9);
            label(equations[puzzle.id] || "□ × 3 = 18", 0, 0, 25, INK, true);
        }
        break;
    case "timeline":
        for (let i = 0; i < 5; i++) { line([[-94 + i*47,-33],[-94+i*47,55]], "#91ad9a", 1); label(`0${8+i}`.slice(-2),-94+i*47,-49,14); }
        [[0,0,2],[1,1,3],[2,2,4]].forEach(([r,a,b]) => rect(-94+a*47,-25+r*27, (b-a)*47-4,18,colors[r]));
        break;
    case "logicgrid":
        grid(8, 5, 22, (x,y,s,r,col) => {
            const visible = r < 3 || col < 4;
            if (visible) rect(x,y,s,s,col === 0 || r === 0 ? MINT : PAPER, "#899d8e", 0);
            if (visible && r && col && (r*2+col)%3 === 0) label((r+col)%2 ? "✓" : "×",x+11,y+11,16,(r+col)%2 ? INK : RED);
        });
        break;
    case "distance":
        [[-86,33],[-59,-12],[-20,18],[10,-43],[38,6],[89,-24]].forEach(([x,y],i,all) => {
            if (i) line([all[i-1],[x,y]], "#648e7870", 3);
            dot(x,y,14,i % 2 ? PAPER : MINT); label(i+1,x,y,15);
        });
        break;
    case "pyramid":
        for (let r = 0; r < 4; r++) for (let col = 0; col <= r; col++) {
            const x = col*36-r*18-17, y = r*28-56;
            rect(x,y,34,25,r === 3 ? MINT : PAPER);
            if (r === 3 || col === 1) label(2+r*2+col,x+17,y+12,14);
        }
        break;
    case "vessels":
        for (let i = 0; i < 4; i++) {
            const x = -93 + i*49, h = 63 + (i*13)%39;
            rect(x, 53-h, 36, h, PAPER, INK, 9);
            for (let j = 0; j < 1+(i+variant)%3; j++) rect(x+3,34-j*15,30,15,colors[(i+j*2)%6],null,3);
        }
        break;
    case "code":
        grid(5, 3, 32, (x,y,s,r,col) => {
            rect(x+2,y+2,s-4,s-4,PAPER);
            if (r < 2) dot(x+16,y+16,7,colors[(r*2+col)%6],INK);
            else label("?",x+16,y+16,15);
        });
        break;
    case "circuit":
        for (let i=0;i<3;i++) {
            line([[-112,(i-1)*35],[-64,(i-1)*35],[-64,i*11-10],[-35,i*11-10]], GREEN, 3);
            dot(-112,(i-1)*35,6,i===1 ? PAPER : GREEN);
        }
        rect(-35,-29,66,58,MINT); label("&",-2,0,31); line([[31,0],[104,0]], GREEN, 4); dot(104,0,9,GOLD);
        break;
    case "molecule":
    case "pipes":
    case "loop":
    case "path":
        grid(6,4,28,(x,y,s,r,col)=>rect(x,y,s,s,(r+col)%2 ? "#f5f6ea" : PAPER,"#acbaad",0));
        if (puzzle.id === "jump-puzzle") {
            [[-70,-42,"S"],[-14,-42,2],[42,-42,3],[42,42,"⚑"]].forEach(([x,y,n]) => label(n,x,y,18));
            line([[-58,-42],[-26,-42]],GREEN,4);
            line([[-2,-42],[30,-42]],GREEN,4);
            line([[42,-30],[42,30]],GREEN,4);
            break;
        }
        if (art === "molecule") {
            for (const [x,y,turn] of [[-42,-14,0],[42,14,1]]) {
                line([[x-28,y],[x,y],[x,y+(turn ? -28 : 28)]],RED,4);
                label("H",x-28,y,15); label("O",x,y,15); label("H",x,y+(turn?-28:28),15);
            }
        } else {
            const points = [[-70,14],[-70,-42],[-14,-42],[-14,-14],[42,-14],[42,42],[70,42]];
            line(art === "loop" ? [...points,[70,51],[-70,51],points[0]] : points,GREEN,5);
            for (const [x,y] of [points[0],points.at(-1)]) dot(x,y,7,art === "loop" ? GREEN : GOLD);
            if (art === "pipes") line([[-42,42],[-42,14],[14,14],[14,-42],[70,-42]],BLUE,5);
            if (puzzle.id === "numberlink") {
                line([[-42,42],[-42,14],[14,14],[14,-42],[70,-42]],BLUE,4);
                for (const [x,y] of [[-42,42],[70,-42]]) { dot(x,y,9,BLUE); label(2,x,y,11); }
            } else if (puzzle.id === "kontakt") {
                dot(-70,14,10,PAPER); label(9,-70,14,12);
                dot(70,42,10,BLUE);
            }
        }
        break;
    case "camping":
    case "mines":
    case "lights":
    case "pegs":
    case "boxes":
    case "rotation":
    case "numbers":
    case "binary":
    case "regions":
        grid(6, 4, 28, (x,y,s,r,col) => {
            const i = r*6+col;
            const mark = (i + variant) % 5;
            const special = (r*3+col+variant)%4 === 0;
            const region = Math.floor(r/2) + Math.floor(col/2);
            rect(x,y,s,s, art === "regions" ? [PAPER,MINT,"#e8d6a5","#c8dde3"][region%4] : special ? MINT : PAPER, "#8da293",0);
            if (art === "camping" && special) shape([[x+14,y+5],[x+5,y+22],[x+23,y+22]],col%2 ? GREEN : GOLD);
            else if (art === "lights" && special) { dot(x+14,y+12,6,GOLD); line([[x+11,y+20],[x+17,y+20]],INK,2); }
            else if (art === "pegs" && (r === 1 || r === 2 || (col === 2 || col === 3))) dot(x+14,y+14,7,special?PAPER:GREEN);
            else if (art === "mines" && special) label("✹",x+14,y+14,16,RED);
            else if (art === "boxes" && special) { rect(x+6,y+6,16,16,GOLD); line([[x+6,y+10],[x+22,y+10]],INK,1); }
            else if (puzzle.id === "suguru" && mark < 3) {
                label((r * 3 + col) % 4 + 1, x + 14, y + 14, 14);
            } else if (!mark || art === "rotation" || art === "binary" && mark < 3) {
                label(art === "binary" ? (puzzle.id.includes("lauter") ? 1 : 0) + (i+variant)%2 : (i+variant)%9+1,x+14,y+14,15);
            }
        });
        if (art === "rotation") label("↻",111,0,37);
        break;
    default:
        throw new Error(`Missing preview illustration: ${art}`);
    }
    return canvas;
}
