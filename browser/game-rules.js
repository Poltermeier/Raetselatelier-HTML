import { translate } from "./language.js?v=6b602bd5";

// The rules shown in a game include the controls and any puzzle-specific limits.
// The shorter catalog text is used separately in the introductory tutorial.
const rules = new Map(`
einsteinraetsel|Match all the attributes to the houses from left to right. Mark a matching pair with ✓. The grid crosses out incompatible cells automatically. Mark a pair with × to eliminate it yourself. Click one of your marks again to clear it.
unbekannte-maschine|The machine uses exactly one of the listed rules. Test values for A and B to identify it in as few tests as possible. Your measurements must rule out every other rule.
luegnerdorf|Assign roles to all 25 villagers. Truth-tellers always tell the truth and liars always lie. Alternators take turns telling the truth and lying in the order of their numbered statements. They can start with either.
zeitliniendetektiv|Reconstruct each person's day. Everyone visits each location exactly once and is in exactly one place at each listed time. Select a location for each open time slot.
balkenwaage|The lower pan is heavier. A weight labeled in grams is a known reference weight added to that pan. Use the comparisons to find each symbol's weight in whole grams. Each weight is between 1 and {upperWeight} g.{testScale}
mustervervollstaendigung|Each tile contains several symbols. Track their shapes, colors and positions separately across the rows and columns. Choose the tile that fits the gap.
zahlenaussage|Find the whole number that satisfies the statement.
fehlende-zahl|Find the positive integer x. Every x in the equation stands for the same number.
wuerfelnetz|Fold the net in your mind. Select the cube whose three marked faces meet at a corner in the same order. You can turn the cube.
gemeinsamer-teiler|Find an integer greater than 1 that divides all six numbers without a remainder. Any common divisor greater than 1 is valid.
distance|Use the numbers from 1 to {points} exactly once. The straight-line distance between consecutive numbers must increase each time. Diagonal distances count. Equal distances are not allowed.
fillomino|Put a number in every cell. Equal numbers that touch along an edge form a region whose size matches that number. Regions of the same size can only touch diagonally. A region can have no given number.
harakiri|Use the digits 1 to 8. Every digit appears once on each of the four rings and each of the four diameters. A diameter joins opposite cells through the center.
schachaufstellung|Place the king, queen, rook, bishop and knight so that none attacks another. Each clue counts the pieces that attack its square. Leave numbered squares free. Choose a piece and tap a free square. Tap the placed piece again to remove it.
friedman-zahlen|Write the target number as an expression using its own digits in the same order. You may use +, −, ×, /, parentheses, powers such as 2^3, and adjacent digits joined as a larger number. Exponents must be integers. Use at least one operation.
summe-produkt|Fill the matrix with distinct positive integers. All rows must have the same sum and all columns must have the same product.
twiddle|Put the numbers 1 to {tiles} in order, reading rows from the top left. Choose a direction and use the round buttons to rotate a {block} block by 90 degrees.
programm-ohne-programmierer|Guide every robot to the star with the same instructions. The arrow shows which way it faces. Turn one way on blue dots and the other way at walls. You may need to turn before starting the loop. Tap blocks on the left. Read the program on the right from top to bottom. “If” applies only to the next step. Choose a count on each “Repeat” block. The green line marks steps up to “End loop” or the end of the section. To reuse steps, put “Define routine A” at the end and add steps below it, e.g. turn left and move. Each “Run A” above runs those steps and then resumes where it left off. On Hard, pick up ◆ and drop it on ★ on each board.
zeitparadoxon|Collect ◆ and reach ★ in the same loop. After 12 moves a new actor starts at S. Earlier actors replay their moves. A plate occupied at the start of a move opens its matching door for that move (a opens A, etc.). Actors can share a tile. Wait to end fills all remaining moves with waits.
wortleiter|Change exactly one letter per step without rearranging letters. Use German words from the studio dictionary, each at most once. Any route to the goal counts. Umlauts and ß count as single letters.
rotate-rings|Free every ring from the board. Drag a ring around to turn it, or tap it for one step. Neighboring rings are joined by small sockets: a ring that runs through a socket only comes out through its gap. While a ring hangs in a socket, the ring holding that socket is blocked. A rod lies across two rings: no gap gets past its ends until one of the two rings is gone. Once a ring hangs nowhere and holds no other ring, it slides off the board. Double rings have two gaps, and candies never turn.{arrows}
rechenfreude|Each symbol stands for a different number from 1 to 9. A symbol has the same value wherever it appears. Find the values from the four equations, then calculate the final expression. Multiplication and division come before addition and subtraction. All divisions have no remainder.
perlenschnursudoku|Use digits 1 to 9 exactly once in every row, column, long diagonal and string of pearls. The nine strings contain nine pearls each. The two colored diagonals share the center cell. There are no additional box constraints.
kistenguck|Place exactly seven boxes. Click a cell to place or remove one. Empty cells count as clear and can be crossed out using Notes. Leave the four colored clue cells empty. Each clue counts all boxes in its row and column in all four directions. Boxes do not hide one another.
breite-plus-hoehe|Divide the entire {dimensions} grid into rectangles. Each rectangle contains exactly one clue giving its width plus its height in cells. Drag across a rectangle to outline it, or click to toggle an individual edge. The game checks once every plot is a rectangle with one clue.
mein-guter-nachbar|Use digits 1 to 6 exactly once in every row and column. Horizontally and vertically adjacent digits alternate between even and odd. There are no additional box constraints.
binaersystem|Click a cell for 0, then 1, then empty again. Each row and column must contain equal numbers of zeros and ones. No three equal digits may appear consecutively. No two rows and no two columns may be identical.
beziehungskiste|Use all nine digits once in the circles. Digits joined by a line must differ by at least 2. Only the drawn lines count as connections. When few digits are given, consider where consecutive digits could go.
denk-denk|Use each digit in the grid's range once in every row and column. The digits in each outlined cage give its target using the shown operation. Subtraction and division use cages of two cells. Subtract the smaller number from the larger or divide the larger by the smaller. Repeats in a cage are allowed across different rows and columns.
kakuro-sudoku|Put digits 1 to 9 in the white cells of the 9 × 9 number area. No digit repeats in a row, column, 3 × 3 block or run. Each arrow gives the sum of the run up to the next clue or grid edge. Starting arrows appear above and to the left of the grid. A run has at most four cells and totals at most 30. The clues on the right list the missing digits in each row. Individual isolated number cells are given.
camping|Pair each tree with exactly one tent beside it horizontally or vertically. Each tent belongs to a different tree. Tents may not touch, even diagonally. The clues on the right and at the bottom count tents in each row and column. Click to place or remove a tent, or use Notes to cross out empty cells. Empty cells count as grass.
kropki-sudoku|Use 1 to 9 exactly once in every row, column and 3 × 3 block. A white dot marks a difference of 1 and a black dot a ratio of 1:2. The pair 1 and 2 uses a black dot. All dots are shown. Where there is no dot, neither relation applies.
windrose|Place each of the digits 1 to 9 once. Use the nine equations to find the digits at the eight compass points. Every equation includes the given center digit. A colon denotes division with no remainder.
rinjin-sudoku|Use digits 1 through {range} exactly once in each row and column. Each heavily outlined region contains different consecutive digits, such as 2, 3 and 4, in any spatial order.
spiral-galaxien|Divide the grid into galaxies. Each galaxy contains exactly one center, is connected through shared sides and looks the same after a 180° turn about its center. Choose a center, then paint a cell to color it and its partner. Cells immediately around a center are fixed.
aquarium|Fill the outlined tanks. A tank has one horizontal waterline, so its cells at or below that level contain water. The edge clues count water cells. Tap any cell in a tank to set its level to that row. Tap the same level again to empty the tank. In Notes mode, use × for a cell you expect to be dry and • for a cell you expect to fill.
battleships|Place the shown fleet. Ships are straight with no gaps. Separate ships cannot touch, even diagonally. Edge clues count ship cells. Switch between Ship and Water to mark cells. Dotted clues are fixed.
musterwiedererkennung|Find all occurrences of the colored pattern. Rotate the template in quarter turns without reflecting it. Click the cell in the grid that matches the outlined anchor.
rekonstruktion|Choose the pieces that tile the whole silhouette. You may rotate pieces. The tiles must fit with no gaps or overlaps. Reflection is forbidden.
farbenkarte|Color the rectangles with as few colors as possible. Rectangles sharing an edge need different colors. Rectangles that meet at a single corner may share a color.
zahlenfolge|Fill in the missing number or pick the number that does not fit. The same rule should apply to the entire sequence.
zahlenlabyrinth|Start in the top row and reach the bottom row. Repeat the displayed divisibility cycle. Move horizontally or vertically to an unused neighboring cell. Click a cell on your path to go back to it.
regelmutation|Reach the star. The diagonal arrow unlocks diagonal moves. The arc lets you jump over a wall. The wall switch swaps walls and paths. Switches, the start and the star stay passable.{diagonalJumps}{phaseToggle}
widerspruchsmechanik|Change as few right-hand sides as possible. Each variable is an integer from 1 to 6. The repaired system must have exactly one assignment. Any minimal repair counts.
unzuverlaessiger-solver|Mark the first inference that does not necessarily follow from earlier statements. On Hard, also build a counterexample. The objects must satisfy every statement before the selected inference and make that inference false.
wettlogik|Compare the options against the objective of the task. Accept a fictional points wager only if its expected value is positive.
schaltmatrix|Turn every light off. + toggles its lamp and the orthogonal neighbors. × toggles diagonals and its own lamp. — toggles the entire row. Two presses cancel out.
netzwerktopologie|Switch the dashed connections on or off. Thick fixed connections remain. The shortest route counts links. Keep the network connected after removing any single active connection and satisfy all the conditions below the board.
stromnetz|Use the Lines panel to set each flow in the direction of its arrow. The second number is the upper limit. Sources supply the stated amounts. Junctions pass on everything they receive. Consumers must receive exactly their demand. You can group several nodes and balance only the lines that cross the group's boundary.
nonogramm|Click to fill or clear cells in the 10 × 5 grid. Right-click or use Mark empty to cross out a cell. Tap a clue to select its line. In the optional mistake mode, each error costs one heart. Choose the mode before placing your first mark. The clues give the lengths of consecutive filled runs in order. Separate two runs with at least one empty cell. The finished picture shows three digits. Once all required cells are filled, the remaining cells count as empty.
bild-nonogramm|The numbers at the edges give the lengths of filled runs. Leave at least one empty cell between runs. Choose Fill or Mark empty, or right-click to place a cross. When the filled runs match a line’s clues, its remaining tiles are crossed out automatically. Tap a clue to select its line. In the optional mistake mode, each error costs one heart. Choose the mode before placing your first mark. Fill all picture cells to reveal the image.
magisches-quadrat|Use each number from 1 through 25 once. Each row, column and both main diagonals must sum to 65.
handwerklich-begabt|Select the person who fits all four clues. Left and right refer to the same row. Above and below refer to the same column.
labyrinth|Connect the start to the finish through open passages. Draw from the end of your path, tap a neighbor, or use the arrow controls. Tap a cell on your path to backtrack to it.
teilbarkeit|Divide the 24 tiles into four connected regions. Each region uses each of the six symbols once. Cells connect along sides. The black center is outside the regions.
rechenchaos|The operators have changed meaning. Read the legend to find what each sign stands for and enter the result of every calculation.
bienensudoku|Place digits 1 to 6 once in the six triangles of each hexagon. Two triangles that meet across a shared hexagon edge must add to 7. A triangle without a neighbor in a different hexagon is always given.
pontifex-hashikake|Join islands along rows or columns of the 10 × 10 grid. A bridge reaches only the nearest visible island in its direction. Click between two islands to cycle from 0 to 3 bridges and back to 0. Use Notes to rule out links. Bridges cannot cross or pass through an island. Each island's number counts its bridges. Join all islands in one network.
kombinationsschloss|Find a four-digit code using digits 0 to 9. Leading zeros and repeated digits are allowed. Each clue gives exact counts of correctly and incorrectly placed digits. Count a guessed digit at most as many times as it occurs in the code. All remaining digits in that guess are absent. Enter the complete code.
denk-denk-pyramide|The bottom row has nine bricks. Use digits 1 to 9, with no repeats within a row. Each upper brick is the sum or positive difference of the two beneath it. The operation may differ between bricks and does not have to be entered.
crossie|Use the digits 1 to 5 exactly once in each row, each column and the gray cross in the center.
sudoku|Fill the grid with digits 1 to 9. Each digit must appear exactly once in every row, column and 3×3 box.
formen-sudoku|Use digits 1 to 9 exactly once in every row, column and thickly outlined region. Each of the nine irregular regions contains nine connected cells and takes the place of a regular 3 × 3 block.
hidato|Use digits 1 to {lastNumber} exactly once. Successive numbers must touch horizontally, vertically or diagonally. The first and last numbers are given.
lauter-einser-und-zweier|Enter 1 or 2 in each cell. The clues on the right and below the grid give the row and column sums. The arrows at the corners show the sums of both long diagonals.
mini-sudoku|Place 1 to 9 once in the 3 × 3 grid. The four corners are given. Each little number at an intersection is the sum of the four large cells around it.
hochhaeuser|Place a house with 1 to {range} floors in every cell. Each height appears once in every row and column. A number on the border tells you how many houses you can see from there. Taller houses hide all lower ones behind them.
strassen|Fill all white cells using 1 to {range}. No number can repeat in a row or column, including given numbers in black cells. A continuous stretch of white cells in a row or column forms a street. Its numbers must form a consecutive set in any order. Keep unnumbered black cells empty.
kaesekaestchen|Put X or O in each available cell. No more than three identical symbols can appear in a row horizontally, vertically or diagonally. A row ends at the edge of the shape. Click to cycle through empty, X and O. Use Notes to mark candidates. The total counts of X and O can differ.
tuer-an-tuer-sudoku|Use digits 1 to 9 once in each row, column, 3 × 3 block and both long diagonals. Digits differ by exactly 1 across every dashed blue edge. All such edges are marked. Adjacent digits without a marking do not differ by 1.
von-1-bis-9|Place each number from 1 to 9 exactly once. The blue numbers to the right and below the grid give the row and column totals. Some numbers are given.
optimal-umgefuellt|Move water between vessels A, B and C to reach the target amounts. Each pour stops when the source empties or the destination fills. You cannot add or discard water. Enter a complete move to animate it and update the levels. The target can be reached in {pours} pours. Add steps with + and choose Done – check target to verify. Any shortest correct sequence counts.
osternest-sudoku|Put exactly two eggs in every row, column and thickly outlined irregular region. Each number counts eggs in the eight adjacent cells, including diagonals. Numbered cells have no eggs. Click to place or remove an egg. Use Notes to cross out empty cells.
zehnergitter|Use all ten digits from 0 to 9 once in each row. Use the blue totals below the columns. Identical digits cannot touch, even diagonally. Some digits are given.
slitherlink|Make a single loop along grid edges without crossings or branches. Each clue counts its cell's edges that belong to the loop. Drag from dot to dot to draw edges. Drag back to take them up again. A tap toggles a single edge. Use Notes to cross out edges.
killer-sudoku|Use 1 to 9 exactly once in each row, column and 3 × 3 block. In each dashed cage, the digits add up to the little number in its corner. A digit cannot repeat in a cage.
numberlink|Join each pair of matching numbers with horizontal and vertical steps. The paths fill all the cells without crossing or branching. Drag from a number from cell to cell to draw a line. Drag back to take it up again. A tap toggles a single link. Use Notes to cross out links.
laserlabor|Place exactly {count} mirrors (╱ or ╲) in the lab. Every laser beam starts at the filled letter and has to arrive at the same letter in a ring. A mirror turns it at a right angle. Mirrors work on both sides, and beams may cross.
gleisbau|Lay one continuous track from the entrance on the left to the exit at the bottom. It never crosses or branches. The border numbers show how many cells of that row or column contain track. Blue tracks are given. Lay track by dragging from cell to cell. Drag back to take it up again. A tap removes the track in a cell or marks an empty cell with ×.
wortgeflecht|Six German words of five letters cross one another. Some letters have been swapped. Green letters are in the right place. Yellow letters belong elsewhere in the same word. Drag one letter onto another or tap both to swap them. You have {swaps} swaps. {needed} are enough.
country-road|Draw one loop through cell centers without crossings or branches. It visits each region once. Each clue counts the cells used in its region. Edge-adjacent unused cells must belong to the same region. Drag from cell to cell to draw a line. Drag back to take it up again. A tap toggles a single link. Use Notes to cross out links.
minesweeper|Find all {mines} mines from the visible clues. A number counts mines in the eight neighboring cells. Numbered cells never contain mines. Click to place or remove a flag. Cross out safe cells using Notes. The board is checked once all mines are marked.
ripple-effect|A region of n cells contains all numbers from 1 to n once. Between two equal numbers k in the same row or column, there must be at least k other cells. The heavy outlines mark the regions.
katzensuche|Place exactly one cat in each row, column and colored region. Cats may not touch, even diagonally. Click to place or remove a cat. Its row, column, region and all adjacent cells are crossed out automatically. Use Notes to rule out other cells.
logic-equations|Assign the numbers 1 to 5 to A through E, one each, to satisfy every equality and inequality. Click the column for the letter's value. The other cells in its row and column are crossed out automatically. Click your choice again to clear it.
jump-puzzle|Jump from S to the green flag. The number on your current cell is the exact jump distance. Jump horizontally or vertically. Click a reachable destination. Only a shortest path counts. The required number of moves is shown above the grid. Use Undo to take back a jump.
shikaku|Divide the whole {dimensions} board into rectangles. Each rectangle must contain exactly one clue giving its area, or width times height in cells. Drag to outline a rectangle, or click to toggle one edge.
suguru|Each region of n cells contains the numbers from 1 to n once. Equal digits cannot touch horizontally, vertically or diagonally.
tatami|Enter 1, 2 or 3. Every number occurs twice in each row and column. Equal numbers cannot touch along an edge. Each outlined mat is a row or column of three cells and contains 1, 2 and 3 once.
kontakt|Connect each number to one blue plate using horizontal and vertical steps. Count all cells in the path, including the number and the plate. Each plate is reached once. Paths fill the grid without crossing or branching. Drag from a number from cell to cell to draw a line. Drag back to take it up again. A tap toggles a single link. Use Notes to cross out links.
fensterkreuz-sudoku|Use 1 to 9 exactly once in every row, column, regular 3 × 3 block, long diagonal and blue 3 × 3 window.
leo-laternenmann|Place lanterns in the free street cells. Each house clue counts all lanterns visible along its row and column. Other houses block the view. Lanterns can see past one another. Click to add or remove a lantern and use Notes to cross out empty cells. When ready, choose Done – check.
hitori|Shade cells until no number appears twice unshaded in any row or column. Shaded cells cannot share an edge. All unshaded cells must connect through edges. Click to shade or unshade a cell. Use Notes to circle cells you think are unshaded. Choose Done – check to verify.
schatzkisten-logik|Exactly one of the {people} people is lying and exactly one chest contains the treasure. A comment about another person refers to their entire speech bubble. “Equally honest” means both tell the truth or both lie. “Exactly one” excludes the case where both claims are true. An implication is false only if its premise is true and its conclusion is false. Click the chest with the treasure.
pfeil-labyrinth|Move from S to the green flag. Move any distance in the direction of your current square's arrow, including diagonals. Use the new arrow only after landing. Click a reachable destination. Only a shortest route counts. The required move count is shown above the board.
schach-labyrinth|Reach the green flag. Move like the piece on your current square: a knight in an L, a bishop diagonally or a rook along a row or column. Land on a piece of the opposite color. You can jump over intervening pieces. None are removed. The piece at your destination determines your next move. Only a shortest route counts. The required move count is shown above the board.
sets|Three cards form a set if, for each feature separately, the cards are either all the same or all different. The features are count (1–3), shape (oval, diamond, wave), fill (empty, striped, solid) and color (red, green, purple). {setsGoal} Select three cards and choose Confirm set. Any valid set counts.
superhirn|Find the secret four-color code from a palette of six in at most {guesses} attempts. {repeats} Feedback tells you how many colors are correct and how many of those are in the right positions. It does not identify individual positions. Pick four colors and choose Submit guess.
solitaer|Jump over a neighboring peg horizontally or vertically into an empty hole. Remove the jumped peg. Each jump counts as one move. Match the target on the right. Choose a peg and then the destination. Done – score rates how close you are. An exact match scores 100.
klondike|Put all cards away on the four foundations, one per suit from ace to king. Build down in the columns with alternating red and black, moving whole runs at once if you like. Only a king may go in an empty column. A click on the stock turns over {draw}, and the top one is playable. When the stock is empty, a click turns it over again.
freecell|Build the four foundations from ace to king, one per suit. Build descending columns with alternating red and black cards. Each of the four free cells holds one card. Any card may go in an empty column. Move an ordered run if you have enough available cells and columns to hold it temporarily.
hearts|You play against three independent opponents. When required, pass three cards at the start of the round. The two of clubs leads. Follow suit if you can. On the first trick, you may discard a penalty card only if you hold nothing else. Lead hearts only after a heart has been played, or if you hold only hearts. Each heart costs one point and the queen of spades costs 13. Take all 26 points to give each opponent 26 instead. When a player reaches 100, the lowest total wins.
mahjong|Clear all 144 tiles in pairs. A tile is free if no tile covers it from above and at least one side is open, left or right. Match identical designs. Any two flowers or any two seasons can be paired.
streichholzraetsel|Move exactly {sticks} to make the equation true. You can change the digits and the plus or minus sign. The equals sign stays in place. Select a matchstick, then an empty segment. Form ordinary digits from 0 to 9 and either + or −. Undo takes back one move.
water-sort|Sort the liquids until each color fills its own vessel. Choose the source and then the destination. You can pour into an empty vessel or onto matching liquid. The connected top layer pours until it runs out or the vessel fills. Any complete valid sort counts. Undo takes back one pour.
abknicker|Draw one closed loop through every cell center with horizontal and vertical steps, without crossings or branches. Turn 90° at a solid blue circle and go straight in the cells immediately before and after it. Go straight through a white circle and turn in at least one of the neighboring cells on the path. Extend the fixed blue starting line. Drag from cell to cell to draw a line. Drag back to take it up again. A tap toggles a single link. Use Notes to cross out links.
lichtstrahl|Draw straight rays from each clue in up to four horizontal or vertical directions. The clue counts all blank cells on its rays, excluding the clue itself. Rays do not turn or cross number cells. They cannot cross or overlap, and each blank cell is used once. Pull a ray out of its number. Drag back or tap the ray to shorten it. Use Notes to rule out links.
kryptogramm|Decode the German sentence. Each cipher letter stands for the same plaintext letter wherever it occurs, and different letters stand for different values. Spaces and punctuation stay in place. AE, OE, UE and SS replace German umlauts and ß. Enter letters in the key to replace every occurrence together. Some letters are given. Use the theme and frequencies to help solve it.
vier-zahlen-ein-ziel|Use each of the four numbers once to make 24. Use +, −, ×, / and parentheses. Multiplication and division come before addition and subtraction. Fractions and negative intermediate values are allowed. Enter any mathematically valid expression and choose Check.
logikschaltungen|Work back from the target outputs to find each 0/1 input. The yellow intermediate readings are additional clues. AND outputs 1 if both inputs are 1. OR needs at least one 1. NOT reverses 0 and 1. XOR outputs 1 if exactly one input is 1. Click an input to cycle through empty, 0 and 1.
pentomino-puzzle|Cover the rectangle with the twelve different pieces of four, five or six squares. Use each piece once without gaps or overlaps. Drag pieces onto the grid or select a piece from the tray and tap the top-left corner of its outline. Tap a placed piece to set its pivot. Drag it to move it. Press R to rotate or M to flip. Use Return to tray to put a piece back. Any complete valid placement counts.
row-shift|Slide the numbered tiles to match the target on the right. There is one empty space. Click a tile sharing an edge with it to slide the tile into that space. The tile leaves a new gap behind. Any legal route to the target counts. Undo takes back a slide.
pipes|Click a pipe to turn it 90° clockwise or right-click to turn it the other way. Join all ends, including those on the edges. {pipeNetworks} Lock icons mark fixed pipes. Undo takes back a turn.
wortspur|Guess the {letters}-letter German word in {guesses} attempts. The feedback tells you if each letter is in the right position, in another position or missing. Ä, Ö, Ü and ß count as separate letters.
buchstabenwerkstatt|Find {words} different German words of at least {length} letters. Use the nine given letters. Every word has to contain the center letter. Each letter tile can be used once per word.
wortring|Use the theme to find the German word. Start anywhere on the ring and read clockwise or counterclockwise, using every position once. Type the word or select the letters in order.
schlaengelwort|Find a German word matching the theme. Follow the drawn lines and use each tile exactly once. Lines that cross without a letter do not connect. Select letters on the grid or type the complete word.
suchsel|Find different German words on the given theme. Tap letters or drag through the grid. Move one tile up, down, left or right at a time. Turn as often as you like. Use each tile once. Tap the last letter to undo a step. Finally, tap the remaining letters from left to right, row by row from the top. They form another word on the same theme.
woerter-im-wort|Find the German word. Each marked range contains exactly the letters of its clue in any order. Shared tiles count for both ranges. Tap a box to note possible letters for that position.
gruppen|Sort the German words into four groups of four. Select four words and check whether they belong together. Each word belongs to one group. On Hard, some words may seem to fit several themes before the complete grouping is clear.
ermittlungsakte|Nordhafen Special Investigations · {caseStory} Everyone is telling the truth. Classify a person only when the revealed clues prove their role. Each confirmed classification reveals a new clue. Diagonally adjacent people also count as neighbors. Use the color palette to mark a person's tile for your own notes.
schach|Play a regular game of chess against Stockfish. Pick your side and the engine's Elo before starting. After the game, choose Analyze game to review the moves, evaluations and Stockfish's suggested lines. Use Draw arrows to mark the board.
vier-gewinnt-klassisch|Connect four of your discs horizontally, vertically or diagonally. A coin toss decides who starts. Tap a column or an empty cell to drop a disc to the lowest free space. You play orange and the engine plays blue.
vier-gewinnt|Connect four of your discs horizontally, vertically or diagonally. A coin toss decides who starts. Tap a column or an empty cell to drop a disc, or tap one of your own bottom discs to remove it. If both sides connect four on the same turn, the player who made the move wins. The third occurrence of the same position with the same side to move is a draw.
symbol-duel|Find the one symbol present on both cards. Tap it on either card to get the next card. Symbols can change size and rotation. Each wrong click adds three penalty seconds. Complete the deck to see your total time.
abalone|Push six of the engine's marbles off the board. You play blue and go first. Select one of your marbles or two to three in a row, then tap a marked cell. A group moves one cell along its row or sideways into empty cells. Along the row you push opposing marbles away if you have more marbles than they do and there is room or the edge behind them: two against one, three against one or two.
affentest|Start the round and remember where the numbers are. They are covered after a short time. Then tap the tiles in the order 1, 2, 3 and so on. If you are ready sooner, tap the 1 early. The first wrong tile ends the round. Higher levels add numbers and shorten the time.
memory|After the start you see all cards for a short time. Then turn over two cards at a time. Matching symbols stay open, different ones are covered again. The game ends when all pairs are open. Higher levels have more cards and show them a little longer.
was-fehlt|Remember the symbols after the start. Then they return without one or two of them. Pick what is missing below. On Easy the order stays the same, from Medium on it is shuffled. From Hard on, two symbols are missing. On Expert you finally show where both stood at the start. One mistake ends the round.
farbfolge|Remember the order in which the pads light up. Once the sequence finishes, tap the same pads in order. Every successful round adds a pad. The score counts completed sequences. Repeating a sequence of 20 correctly wins the game. If you keep playing, the next full sequence plays once at a slower speed. A wrong pad ends a normal game. In practice, you can replay each sequence.
farbfolge-extrem|Remember the sequence of lit squares on the 3 × 3 grid. Once it finishes, tap the same squares in order. Every successful round adds a square. The score counts completed sequences. Repeating a sequence of 20 correctly wins the game. If you keep playing, the next full sequence plays once at a slower speed. A wrong square ends a normal game. In practice, you can replay each sequence.
minotaurus-labyrinth|Reach the green exit (Z) and escape the Minotaur. After you move or wait, it pursues you up to two squares. For each step it tries the horizontal direction first, then the vertical one. Walls block both figures. You must still survive the pursuit after reaching the exit.
spiegellabyrinth|Move both figures together. Up and down work the same on both boards. Left and right swap on the right board. A wall stops only the figure that hits it. Both figures must be on their goals at the same time.
quoridor|Reach the top edge of the board. Move your pawn or place a wall each turn. To place a wall, pick an orientation and tap a marked intersection. Each side has ten walls, and both pawns must always have a path to their goal. You can jump over an adjacent opponent if space permits. If a wall blocks the jump, you can step diagonally around the pawn.
amazons|Each side has two amazons on the 6 × 6 board. Move one like a chess queen, then shoot an arrow along a queen's line from the new square. The arrow's square is permanently blocked. The first player unable to make a complete move loses.
reversi|Black goes first. Place a disc so it brackets at least one opposing disc between the new disc and one of yours. Flip all bracketed discs in horizontal, vertical and diagonal lines. If you have no legal move, pass. If neither side can play, the most discs wins. Equal scores are a draw.
hex|Place a stone on an empty hex each turn. Connect the blue top and bottom edges with a continuous chain of your stones. The engine is trying to connect the red sides. There are no draws.
`.trim().split("\n").map(line => line.split("|")));

const caseStories = [
    ["Fracht ohne Papiere", "Cargo without Papers. A container with forged shipping papers turns up on the quay."],
    ["Die Nacht im Depot", "A Night at the Depot. Wagon numbers in the harbor railway's delivery books have been altered."],
    ["Der Schlüssel zum Leuchtturm", "The Lighthouse Key. Original nautical charts have vanished from the lighthouse archive."],
    ["Die doppelte Rechnung", "Two Invoices. The shipyard paid two forged invoices for the same repair."],
    ["Die stumme Boje", "The Silent Buoy. The harbor buoys' maintenance records were replaced just before an inspection."],
    ["Das Siegel aus Blei", "The Lead Seal. Counterfeit customs seals turn up on several storage crates."],
];

const quantities = {
    regelmutation: { diagonalJumps: (text) => text.includes("diagonal springen") ?
        " With both abilities, you can also jump diagonally." : " Jumps are horizontal or vertical.",
        phaseToggle: (text) => text.includes("bei jedem Betreten") ?
            " Both abilities stay active. The wall switch toggles on every visit." : "" },
    balkenwaage: { upperWeight: /1 und (\d+) g/, testScale: (text) =>
        text.includes("eigene Kombinationen") ? " You can weigh your own combinations against one another." : "" },
    distance: { points: /1 bis (\d+)/ },
    twiddle: { tiles: /1 bis (\d+)/, block: /(\d+\s*×\s*\d+)[- ]Block/ },
    "rotate-rings": { arrows: (text) => text.includes("Pfeilringe") ? " Arrow rings only turn the way their arrows point." : "" },
    "breite-plus-hoehe": { dimensions: /(\d+\s*×\s*\d+)/ },
    "rinjin-sudoku": { range: /1\s*[-–]\s*(\d+)/ },
    hidato: { lastNumber: /1 bis (\d+)/ },
    strassen: { range: /1 bis (\d+)/ },
    laserlabor: { count: /genau (\d+)/ },
    klondike: { draw: (text) => text.includes("deckt 1 Karte") ? "1 card" : "3 cards" },
    hochhaeuser: { range: /1 bis (\d+)/ },
    "optimal-umgefuellt": { pours: /höchstens (\d+)/ },
    minesweeper: { mines: /alle (\d+) Minen/ },
    shikaku: { dimensions: /(\d+\s*×\s*\d+)/ },
    "schatzkisten-logik": { people: /der (\d+) Personen/ },
    sets: { setsGoal: (text) => text.includes("zwei Sets") ?
        "Find two sets among the fifteen cards. The sets cannot share a card." : "Find one set among the twelve cards." },
    superhirn: { guesses: /höchstens (\d+)/, repeats: (text) => text.includes("mehrfach") ?
        "A color may occur more than once." : "All four colors are different." },
    streichholzraetsel: { sticks: (text) => {
        const count = text.match(/genau (\d+) Streichh/)?.[1];
        return count === "1" ? "one matchstick" : count && `${count} matchsticks`;
    } },
    pipes: { pipeNetworks: (text) => text.includes("Nur gleiche Farben") ?
        "Only connect pipes of the same color. Each color forms its own connected network." : "All pipes form one connected network." },
    wortgeflecht: { swaps: /Du hast (\d+) Züge/, needed: /(\d+) genügen/ },
    wortspur: { letters: /mit (\d+) Buchstaben/, guesses: /in (\d+) Versuchen/ },
    buchstabenwerkstatt: { words: /Finde (\d+)/, length: /mindestens (\d+)/ },
    ermittlungsakte: { caseStory: (text) => caseStories.find(([title]) => text.includes(title))?.[1] ||
        "Use the opening clue to begin the investigation." },
};

export function englishRules(puzzle, german) {
    if (puzzle.id === "schachraetsel") return translate(german);
    if (puzzle.id === "regelmutation" && german.includes("aktiviere unterwegs")) {
        return "Reach the star and activate all rule tiles. Each tile changes how later commands move you the first time you enter it.";
    }
    if (puzzle.id === "schlaengelwort" && german.includes("Einige Felder dürfen übrig bleiben")) {
        return "Find a German word matching the theme. Follow the drawn lines and use each tile at most once. Some tiles may remain unused. Select letters on the grid or type the complete word.";
    }
    const template = rules.get(puzzle.id);
    if (!template) return puzzle.rules[1];
    let complete = true;
    const english = template.replace(/\{(\w+)\}/g, (_, field) => {
        const source = quantities[puzzle.id][field];
        const value = typeof source === "function" ? source(german) : german.match(source)?.[1];
        if (value == null) complete = false;
        return value ?? "";
    });
    return complete ? english : puzzle.rules[1];
}
