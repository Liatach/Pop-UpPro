# Pop-Up Pro guide

The full reference: every setting, mechanism and export option. For a quick
start, see the [README](../README.md).

## Use

1. **Card**: A5 (A4 folded, the default), A6, 150 mm square or custom.
   **Opens**: *Picture Book* (the default) opens both pages out from the
   spine, like a book on its spine; *Right Page Flat* or *Left Page Flat*
   keeps one page on the table while the other turns over. **Opens To** is
   how far it opens: 180° (flat on the table) unless it is a card that
   stands part open (below).

   To turn through the card like a page in a book, set **Page Turn** in the
   **Movement Test** and press **Open and Close**: *Turn to the Left* starts
   shut with the right page on the table, opens, and shuts with the left
   page on the table; *Turn to the Right* is the other way about. A card
   that stands part open tips over while it is held open. Not for carousels
   or stages.
2. **Build Card**. The first build adds a cube to play with, sets the scene
   up (below), puts a camera past the bottom end of the spine, looking down
   along it so the whole card shows as it unfurls, and keys a movement test:
   press **Play**, or drag the timeline.
3. **Mechanisms**: add, remove and tune them. The **+** menu has a column
   for each place things go: on the card's fold (by family), in a stage,
   and on whatever is selected. With **Live Rebuild** on (the
   clock icon) the card updates as you drag values. Tick the box beside a
   mechanism to pick it as well as the active one, then use **Align** (under
   the list) to line them up or space them evenly ([Align](#align)).
4. **Set Up Scene** (runs by itself the first time you build a card or make a
   carousel in a file; press it again any time): settings chosen to make
   folds easy to read and to stay light on modest graphics cards.
   * Material Preview lit by Blender's dawn HDRI (*sunrise.exr*).
   * A gentle **Sun** (0.6, from above left): each panel takes its own
     shade and shadows fall inside the stage, which tells a valley fold
     from a mountain fold at a glance (no more inside-out illusion).
   * **Fold Lines**: the Wireframe overlay showing only edges where panels
     meet at an angle.
   * Light ambient occlusion in the creases, kept sharp: EEVEE's screen-space
     AO ("fast GI", AO only) at half resolution, nothing ray traced (the
     paper is matt, so it never needs to be) and no blur filter. A
     one-eighth resolution, as in many files, is what makes it look smeared.
   * The Standard view transform (true colours), on the carousel and every
     stage.
   * A **Camera** past the bottom end of the spine, above the card, framing
     it from shut to fully open (framed for an A5 card and scaled with it; for a
     carousel, the whole ring). It becomes the scene camera (a new file's own
     Camera would otherwise win); turn off *Make It the Scene Camera* in the
     button's options to keep yours.
   * **Render Look** (the sun menu beside Set Up Scene): how finished
     renders are lit. The viewport keeps its own light, and painting,
     baking and printing never use any of it.
     * *Clean* (default): even white light, no sun, against a soft grey.
     * *Showcase*: a soft, faintly cool sky and a render-only key sun, so
       every fold casts a crisp shadow (64 render samples).
     * *Dawn*: Blender's sunrise light (the one Material Preview uses) with
       the sun: white paper turns warm where the low sun strikes and blue
       where only the sky reaches it (64 render samples).
     * *Your Own*: your scene's own world and lights.
     * *Studio*: a photo studio's light (Blender's studio HDRI) and the
       key sun: soft, even light with real reflections for metallic and
       glossy parts (64 render samples). Lights you add yourself still
       shine too.
   * **Print Layout in Renders** (the grid button beside the Render Look,
     off by default): show the flat print layout in renders as well as the
     folded card. On a carousel the button sets every stage.
   * **Paper Texture** (off by default): a fine grain as a bump, so colours
     and prints are untouched. It is one node group, *Pop-up Paper Texture*:
     put your own paper texture inside it and every card uses it.
5. **Open**: slider and 0/45/90/135/180° buttons. Under it, **Movement Test**
   is folded down to a play button and its length in frames; unfold it for
   **Open To** (degrees; a carousel up to 360), **Opening**, **Hold Open**
   and **Closing** (seconds), and **Open** (keys just the opening) or
   **Open and Close** (the whole cycle, setting the scene's end frame). Each
   press replaces the previous test. **Paper** folds away the same way,
   showing its thickness, with Stop at Paper Thickness and Solid Paper
   inside.
6. **Checks** sits right under the card panel. Its header says *all clear*,
   or turns red with how many things to fix: paper that would tear, panels
   poking through a page, pieces sticking out of the closed card, pieces
   too big for the sheet. Click one to select the mechanism it's about.
   **Plan View** at its foot shows the card squashed
   flat and see-through, to see what overlaps what ([Plan View](#plan-view)).
7. **Artwork**: **Draw Anywhere** draws on the card with Grease Pencil, folded
   or flat, across folds, and puts it on the paper ([Artwork that stays on
   the paper](#artwork-that-stays-on-the-paper)); **Image on a Piece** places
   pictures.
8. **Export PDF** writes every sheet into one PDF, a page each at its true
   size, ready to print at 100%; **Export SVG Sheets** writes one SVG per
   sheet, for editing or a cutting machine.

### Closing and paper thickness

* **Paper Thickness** (default 0.3 mm, typical card stock).
* **Stop at Paper Thickness** (on by default): Open 0 is where the pages meet
  the folded mechanisms, not 0°, so a closed card doesn't squash everything
  through itself. The sidebar shows the angle it stops at. Turn it off for a
  card that closes to exactly 0°.
* **Solid Paper** (on by default): gives the card real thickness (behind the printed side)
  for renders. Panels of one piece share the vertices of the fold between
  them, so the paper meets itself at every fold (a cube's dipped lid no
  longer pokes out past its walls, and halves don't open a slit along their
  crease). Modifiers you add to the card after it are kept on rebuild.

### Card sizes

A6, A5, A4 and A3 (from a folded A5, A4, A3 and A2), Half Letter and Letter
(folded US Letter and Tabloid), a 5 x 7 in greeting card, 150 mm square, the
common picture-book trims (8.5 x 8.5, 8 x 10, 10 x 8, 7.5 x 7.5 and
8.5 x 11 in), or Custom. Loose pieces go on the **Piece Paper** sheet, which
includes 12 x 12 and 12 x 24 in cutting mats. A piece too big for the piece
paper either way round gets a sheet of its own the size of the card's sheet
(turned if that fits better), and the checks say so; pick a bigger Piece
Paper to keep them together.

### Mechanisms (all lengths in mm)

The mechanism selected in the list is tinted orange on the folded card and the
layout. This is viewport only and never rendered; the pointer button under
**+** and **−** turns it off. **Duplicate** (under **−**) copies the
selected mechanism with its settings, creases, cuts and openings, 15 mm
further along its fold. New names keep counting up (Cube 1, Cube 2, Cube 3),
never reusing a number still in use.

| | What it is | Settings |
|---|---|---|
| **V-fold** | A folded piece glued along two lines that meet on a fold ([Tutorial 2](https://www.youtube.com/watch?v=Lm2RYojO-q8), [Tutorial 3](https://www.youtube.com/watch?v=MvbGJxH-1pg)) | Position, Fold Length, Glue Length, Glue Angle (fold to glue line), Piece Angle (centre fold to glue edge), tab size and side, symmetric or separate left/right. **Shape: Panels, Beak** (two triangles meeting at a point), **or a beak on one side and a panel on the other** |
| **Asymmetric V-fold** | A V-fold with different glue angles each side, whose crease leans over; it carries what stands on it off the card's centre ([Tutorial 4](https://www.youtube.com/watch?v=N-mv6ePRNAc), [Tutorial 29](https://www.youtube.com/watch?v=1OqP1pXhDUQ)) | As the V-fold, plus Glue Length R, Glue Angle R, Fold Flat and Lean |
| **Mouth** | A slit across a fold with two pairs of triangles cut into the paper; the jaws open as the card opens | Slit Position, Jaw Length (slit each side of the fold), Upper Jaw, Lower Jaw |
| **Box fold** | A separate strip glued across a fold (parallel fold; [Tutorial 1](https://www.youtube.com/watch?v=RVZEsnzJTqM)) | Position, Height (along the fold), Width Left, Width Right, tab size |
| **Box layer** | The same parallel fold cut into the paper itself ([Tutorial 5](https://www.youtube.com/watch?v=BvF15GfYwVc), [Tutorial 6](https://www.youtube.com/watch?v=9xRj1-OUX64)) | Position, Height, Width Left, Width Right |
| **Stand-up** | A picture held off the background by a bridge, or flat on a leg ([Tutorial 5](https://www.youtube.com/watch?v=BvF15GfYwVc)) | Picture (Upright or Flat), Position, Bridge or Leg Width, Bridge Height, Out From Back, Picture Width and Height, tab size |
| **Roof** | A peaked roof over a stage: the background cut to a gable, a V-fold glued along its eaves | Ridge Starts, Roof Slope, Eaves Length, Ridge Length, Level Ridge (or Piece Angle), tab size |
| **Cube (180°)** | A box standing on one corner edge on the fold; it rises as the card opens flat. **Width Right** makes the base a rectangle (its lid is creased at 45 degrees from the front corner: a right-angled triangle on the shorter wall, a trapezoid on the longer). Stands on the spine, a box fold or strap, a stand-up, a floor's corner, a V-fold's glue folds or inside a V-fold (on its crease) | Position, Size, Height, Lid (Peaked, Dipped or None), base tab size and side |
| **Tube** | Hexagon, box or recessed tube on two parallel sticking strips ([Tutorial 72](https://www.youtube.com/watch?v=6FKi95a14N4)); on the spine, a box fold or strap, a stand-up, a V-fold's glue folds or inside a V-fold | Position, Strip Distance, Side Length, Height, Front and Back Width, each Pointed Out or In, base tabs, Roof (None, Pointed, or Flat with Peak/Dip and Overhang) |
| **Tether** | Wall from a tube's corner or crease to another tube or to a foot on a strip | From (tube and point), To (another tube's point, or a foot on the left or right strip), Height, Bend, Slack |
| **Pyramid** | Pyramid, hexagonal pyramid or tent on two parallel sticking strips ([Tutorial 21](https://www.youtube.com/watch?v=jZDHbUhV6Ms)) | Position, Strip Distance, Base Length, Height, Ridge, Front and Back Width, each Pointed Out or In, base tabs |
| **Flap** | A lift-the-flap worked by a pull tab, with its own **Pull** slider; works with the spread open | Page, From Spine, Up the Page, Hinge edge, Width, Length, Hinge Tab, Lift angle, Glue Point (5 mm from the hinge by default), Strip Width, Slit Gap, Pull Tab, Flaps, Step |

### Cube (180°)

Four walls in one strip with a closing tab. The two front walls are a V-fold
on the fold (45° glue lines, square corners), glued down by the base tabs;
the back walls follow as a parallelogram. The lid is in two parts on the
front walls, creased at 45 degrees from the front corner and joined by a
glue tab: it rises to a ridge (Peaked) or sinks into the box (Dipped) as the
card closes. On a square box that's two right triangles meeting on the
diagonal; on a rectangle, a right-angled triangle on the shorter wall and a
trapezoid on the longer.

![A rectangular cube with a dipped lid, at 178, 140 and 100
degrees](images/rect_lid.jpg)

**Lid: Dipped, on a Strut** lets the box be a rectangle as long as you
like either way along the 45° from the crease. The lid is the dipped lid
above, creased at 45° from the front corner (the triangle on the shorter
wall, the trapezoid on the longer), and inside the box a strut holds the
lid's larger side: a V-fold of two panels across a crease up its middle,
parallel to the front corner, with a tab at its foot glued to the short
wall's page and a tab at its top, on the other panel, glued under the
lid's larger side. As the card closes the strut pulls the lid's larger side
in and down, so the long box folds flat as neatly as a cube does. **Strut
In (F)** sets how far in from the front corner the strut stands (along the
page and along the corner alike); Checks says if it's outside the box or
there's no room for it.

![A rectangular cube with its dipped lid on a strut, seen from behind, at
178, 140 and 100 degrees](images/strut_lid.jpg)

![The same with the front walls cut away to show the strut, at 178, 145 and
115 degrees](images/strut_cutaway.jpg)

A dipped lid's crease is a valley seen from above, so other mechanisms can
stand on it like on the card's spine: pick the cube in **Stands On** and
**Fold: Roof Crease** (the default on a cube with a dipped lid), positions
running back along the crease from the front corner.

![A V-fold on a rectangular cube's dipped lid, at 178, 140 and 100
degrees](images/lid_host.jpg)

A cube is a tower whose front corner closes on the fold, so it takes a
castle tower's **Tower Roof** (Pointed or Flat, with Overhang) and **Collar**
(balcony or tapered top, railings, tiers) too: the same settings as a
tower's, in place of the lid. The roof's and collar's tabs glue over the
cube's closing tab at the back corner (glue on glue is fine).

![A cube with a pointed tower roof and a collar with a railing, at 175, 115
and 55 degrees](images/cube_tower.jpg)

**Pop-up House** (Birmingham 49, in the **+** menu) is a cube with a
rectangular base and **Tower Roof: Gabled**, at the book's sizes: walls 65
by 45 mm and 35 high, gables 20 higher, the roof 5 mm past the walls. Two
facing walls get gable ends (**Turn Roof** for the other pair), a rib joins
their tips, and the roof, creased along its ridge, is stuck only to tabs on
the rib. Each half rests on the tops of the walls on its side: the walls
push it open as they spread and let it down as they shear flat, so they
never come through it. Nearly shut, as the house leans over, the overhang
reaches the page (from about 75° at the book's sizes): Checks says so. In
card the overhang just flexes there; a steeper roof (more **Gable Height**)
or less **Overhang** makes it later and smaller. A gabled roof takes the
place of a cube's lid.

![The pop-up house at 175, 100 and 60 degrees](images/house.jpg)

### Tubes and tethers (parallel sticking strips)

A tube's side walls are glued to two strips parallel to the fold, the same
distance either side of it. Its front and back are pairs of walls whose
creases stay vertical above the fold, so the tube stays upright and folds
flat. A pair as wide as the strip distance gives a flat face when the card is
open flat (a box); wider pairs point out (a hexagon) or in (a recess).

**Battlements** (a tube with no roof) cuts notches, **Notch Depth** deep,
along the top of its straight walls, merlons left at both ends of each. The
walls fold as before. A tower's own top is left whole (a tower has its own
battlements), and round walls aren't notched.

**Front / Back: Round** makes a cylinder (Birmingham 68): the wall pair
curves round from the side walls to a crease above the fold (F at the front,
G at the back), straight when the card is shut and round as it opens. Picked,
it sets the width to a quarter of the circle through the strips, so each end
is a half circle when the card is open flat; wider walls bulge further. Each curved wall is
modelled as eight narrow facets with no folds drawn between them on the
pattern: score only F, G and the side walls' edges and let the card curve.
A tube round at both ends names itself Cylinder. A flat roof follows the
curve; a pointed roof needs straight walls. A tube's walls can't curve
narrower than about 1.4 times the strip distance (Checks widens them).

**Loop** (Birmingham 16, in the **+** menu): a ring of card on two tabs, a
cylinder whose side walls are short flats with a tab under each (**Side
Length** 14 mm, so the tabs are wide enough to hold).
The tabs glue down **Strip Distance** either side of the fold, mirrored, and
that distance sets its size: open flat, the ring is about twice it across.
It flattens to a lens as the card shuts, creased at its two ends (F and G).
Change the strip distance and set the front and back walls to a quarter of
the new circle (Checks widens them if they're too short); wider walls make
a taller oval. A tube's base tabs reach their full **Tab** size out from the
wall however short the wall is.

**Top Radius** (round front and back): a slice of a cone. The top is that far
from the middle where the bottom is the strip distance: smaller and the walls
lean in (a lampshade the right way up), bigger and they flare out (the panel
shows the lean). Every wall turns about the cone's point, which rides up and
down above the fold as the card opens (like a pyramid's apex), so it still
shuts flat; the round ends' facets keep their crease on the middle line. It's
cut as a curved band (two bands if it would wrap too far round to cut in one
piece). 0: straight up (a plain loop or cylinder). **Lean** is the same
setting as an angle, the walls' lean in from upright (less than 0 flares
them out): set either and the other follows, Top Radius = Strip Distance -
Height x tan(Lean). A cone takes a **Flat** roof as a lid, the shape of its
top, in two halves hinged on the side walls' tops: **Peak** stands it up as
the card shuts, **Dip** tucks it down inside (the walls must be at least as
tall as Top Radius), and **Eave** lets a peaked lid overhang. No other roof
on a cone.

With walls **all straight** (Out or In, no roof), **Top Radius** makes
mechanism 51's shapes: a faceted funnel that narrows to the top, or a bowl
that flares. The side walls' tops sit Top Radius from the middle; the front
and back walls are as wide at the foot as you set them and scale with the top.
Every wall is flat and it folds completely flat. A flared one unrolls long:
use **Strips: 2** to cut it in two.

![A loop, and behind it a cone (a loop with a smaller Top Radius), at 175,
115 and 55 degrees](images/loop_cone.jpg)

**Loop with a Muzzle** (in the **+** menu; or tick Animal Face on any loop
or tube) is Birmingham 17 taken as the next step from the loop: the top edge carries on up
past the front crease as a muzzle, and a bite taken out of the end of the
crease, its edges stuck together, folds the muzzle back over the loop into a
nose. Stiff paper can't curve, so the bite is a dart between two flat
facets, one each side of the front crease, each creased off the wall's top
(straight across the curve of a round wall, from the crease to **Muzzle
Width** along it). **Muzzle Length** is how far it rises past the wall and
**Nose Dart** the angle cut out each side. Shut, the muzzle leans back by
just its dart; it folds further back as the loop opens, and lies flat back
when the front has opened as far as the dart allows. Past that real card
curves and this can't follow: Checks says so (narrow the dart or the
muzzle). The loop's base tabs become the book's glued **ears**: pointed, out
from the loop, **Ear Size** from the wall's foot, glued down at **Ears At**
10 and 2, 9 and 3 or 8 and 4 o'clock round the face (leaning back, straight
out or forward). From the **+** menu it comes a little conical (**Lean**
15°, narrower at the nose).

A round loop's face is cut as Birmingham's pattern: one band, symmetric
about the centre crease C, its ends joined at the back of the loop by a tab
(the book's K under L). Its round ends are a few regular facets, the one
each side of C as wide at the top as Muzzle Width (rounded to a whole
number of facets round the loop): the muzzle is creased off that facet's
top edge and the forehead across it, so each meets the loop along one
straight crease with no gap. Both darts are as wide as let them close at
every opening (Nose Dart at most). Its measures, in the panel:

* **Loop Diameter**: across the loop at the page.
* **Forehead Join**: how far up C from the forehead's edge its sides are
  joined (the book's M under N): a bite out of the foot of C, its edges stuck
  together by a tab, each side creased from there across the facet beside C
  to its foot's far corner. 0 leaves the forehead an open arch.
* **Nose Crease**: C between the eyes, from the forehead join to the muzzle.
* **Muzzle Join**: the muzzle's seam, held by a tab (the book's H under J).

A muzzle also goes on a tube with a pointed front. Draw the face on it, and
erase its art to shape it.

![An animal face on a slightly conical loop, at 175, 130 and 80
degrees](images/animal_face.jpg)

![Cones with lids: peaked in front, dipped behind, at 175, 115 and 55
degrees](images/cone_lid.jpg)

**Animal Face** (**+** menu > Animal Face): a mirrored low-poly face
standing on the fold, cut and flattened like papercraft, glued down by its
ears, that stands up as the card opens and crushes flat as it closes.

Its pattern is a hand-made koala's, facet for facet as its creases were
drawn on the flattened card. Down the middle of the piece runs the nose
crease C (from between the eyes to the nose's tip), the fold that joins the
two halves. Each half has a band of quads, two rows of three, from C out to
the ear's hinge; above it the forehead, three triangles round to the top of
the head; below it the muzzle's two over the nose's tip, then the mouth, a
slot cut in from the side, with the jaw's three facets below it round to
the chin. The forehead, muzzle and chin seams are stuck to the other half
by tabs; the ears are glued down flat on the pages.

Open flat, the face stands up from its pattern with every facet kept its
shape, the seams and C in the mirror plane and the ears' hinges on the
card; that decides where the ears glue down. As the card closes, the ears
ride their pages and every other corner follows, solved step by step down
from open flat, until shut it lies pressed flat between the pages; the
seams down the middle stay ridges all the way, never caving in. Each
crease also has a light spring, as creased card does: open flat, whatever
the facets leave free sits a little mountain; on the way shut each crease
is held lightly to its fold open flat, let go over the last 45 degrees as
the pages press it flat. The
koala's quads can't all stay perfectly flat on the way (the real card gives
a little): each is two triangles across its shorter diagonal, with no crease
printed there, bending a hair where it must.

**Pattern** picks the hand-made face it's built on: the **Koala** (a long
nose and muzzle, a smile) or the **Goblin** (no muzzle, its mouth a big
frown turned down past the nose's tip, the jaw tucking up under it, a
pointed ear; an extra row of quads up C and an extra column by the mouth).
Choosing one sets the landmarks to that face as it was made.

Its landmarks, in the panel (in mm):

* **Nose At**: where the middle of C is, up the fold. **Cheek**: how far
  out from C the ears' hinges are.
* **Forehead**, **Nose**, **Muzzle**, **Chin**: the seams and crease down
  the middle: from between the eyes over the top of the head (a seam), C
  to the nose's tip, the tip down to the mouth (a seam; 0 for none, the
  upper lip running straight off the nose's tip: a goblin can have one
  added, carried on down C's line), and from the lower lip back under the
  chin (a seam).
* **Mouth Out** and **Mouth Down**: where the mouth's corner sits, out from
  C and down from the nose's tip (minus: above it, beside the nose). With
  Mouth Angle and Muzzle these take either pattern to the other's mouths:
  a koala with the goblin's frown (Out 24, Down 13, Angle -30), a goblin
  with a muzzle and the koala's corner. Mouth Out 0 leaves the corner where
  its pattern has it (faces saved before 0.94).
* **Mouth Width** (the slot at its corner, inside the cheek), **Lower Lip**
  (from the corner out to the chin: how deep the mouth is), **Mouth Angle**
  (the lower lip, chin and jaw turned about the mouth's corner: a smile one
  way, a frown the other) and **Jaw** (from the mouth's corner back towards
  the ear).
* **Ear Size**: how far each ear reaches across its page (0: none). Cut its
  shape as you like.

Checks says when the face can't stand up from its pattern at those
landmarks without stretching. Paste pictures on any facet.

![An animal face, from the front, at 178, 90 and 45 degrees](images/head.jpg)

![Part way shut, at 60, 42 and 25 degrees: the nose's tip and the chin
stay ridges](images/head_side.jpg)

![Closing: at 30, 15 and 6 degrees, lying flat between the
pages](images/head_close.jpg)

![The goblin, at 178, 120 and 70 degrees](images/head_goblin.jpg)

![A koala given the goblin's frown: Mouth Out 24, Down 13, Angle -30 (its
long muzzle hangs over the mouth)](images/head_frown.jpg)

![Two more: the koala with the goblin's frown (below); a goblin with a
muzzle and the koala's mouth corner (above); at 178, 120 and 60
degrees](images/head_mouths.jpg)

**Back-to-Back Pair** (Birmingham 53, **+** menu > Back-to-Back Pair
(parallel strips)): the simplest thing on two parallel strips, two pieces of
card glued back to back, each glued down by a tab on a strip (**Strip
Distance** either side of the fold) and bending up from it into the joined
top, which stands upright over the fold. **Leg Length** is each piece's
length from its tab to where they're glued together, **Top Height** the
joined part above that, **Width** along the fold; **Tab Side** folds the
tabs out from the fold or in under the legs. The bend is low poly: each leg
a run of narrow facets round a circular arc, upright where the pieces meet;
shut, the legs are straight, and open flat they bend furthest. The legs must
be at least 1.4 times the strip distance to reach the strips (Checks says
so). Paste a parrot, a tree or a figure on either side of the top: a
picture on the pair goes on the top (the legs aren't offered).

![A back-to-back pair, at 178, 130 and 80 degrees](images/pair.jpg)

**Balconies**: with a tube or cube selected, the **+** menu adds a
**Balcony** on its left or right wall, or **Balconies on Both Side Walls**;
with a box fold selected, a **Balcony in Front**. A balcony is a box fold
standing against the wall: its top is the floor, **Height** up the wall,
**Depth** out from it, and its front is the leg under the floor. **Railing**
sticks a strip on the outside of the leg standing that far above the floor
(any box fold can have one); **Open Railing** cuts it into posts under a top
rail. **Front: Arches** cuts the leg into an arcade (**Arches** across), so
the balcony stands on pillars. It stays parallel to the wall and the floor to
the page, so it folds flat with them. A tube's balconies go on its side
walls. Its front and back walls swing round as the card closes, and every
corner round them (and round a tower's outside) opens out as it shuts: a
floor hinged on each wall would have to bend at the corner, so a balcony
can't wrap round them.

**Strips**: a tube's walls are one strip of paper round all six walls, or,
at 2, two strips (the left side and the front, the right side and the back),
each with a tab glued inside the other's side wall, so a big tube or castle
fits the print sheet. Checks suggests it when the strip is too long.

Every wall in this family leans together, halfway between the pages, and
every crease stays parallel, so one tube can pull others into shape:

* **Tethers** join a tube's corner or crease to another tube's, or to a small
  foot glued on a strip. A tether stays flat (no crease) when its ends keep
  the same distance apart, such as two corners on the same strip. Otherwise
  it gets a crease, sized so it still folds flat when the card shuts, for
  example a tether crossing the centre. **Bend** picks the side the crease
  goes (Auto keeps it between the strips).
* All tubes joined by tethers must share the same **Strip Distance**: a strip
  further out sits lower, so the walls would have to slide.
* Anything standing at strip level must stay between the two strips, or it
  would pass under the pages as the card closes. The checks warn if a tether
  swings outside.
* Tethers whose ends would collide, or meet head-on along the fold as the
  card shuts, can't fold flat and are refused.

Their fold angles are solved when the card is built and stored in the rig as
driver curves (sampled every degree, more finely where needed), so the rig
still needs no scripts.

### Castle towers (towers in a tube's corners)

Birmingham's parallel castle: a box-shaped tube (front and back as wide as
the strip distance) with a tower standing up each inside corner. A front or
back that points out (wider than the strip distance) has a crease a tower
can stand in too, inside: with both, a hexagonal castle with six towers;
with one, a pentagon with five. **Add →
Castle** makes one with a roofed tower in all four corners; with a tube
selected, the **+** menu adds a **Tower in Every Inside Corner** or one in a
corner you pick. Any glued box fold can stand there: set **Stands On** to the
tube and **Fold** to an *Inside Corner*.

* A tower's pieces are laid out on the sheet standing up, as they stand
  in the castle, and on a tower's face an opening's **Y** runs up the
  tower. A box fold added on a castle's corner is named for it (**Castle 1:
  front tower**).
* Seen from inside the castle, each side corner is square when the card is
  open flat and opens out to 180° as it shuts; a front or back crease closes
  to 0° instead, like the spine. A box fold lies flat either way. A tower is a box fold on that
  corner: its two outer faces are the castle walls themselves, which rise to
  the tower's top over its width; its two inner faces are a strip folded
  into an L whose tabs glue inside the walls (**Along Wall** left and right,
  **Tower Height**, **Position** up the corner). It squashes into a diamond
  and lies flat with the walls.
* **Roof: Gabled** (Birmingham 49, the pop-up house) gives a tower gable
  ends on two of its faces (one a castle wall, the other the inner face
  across from it, **Turn Roof** for the other pair), **Gable Height** above
  the tower, and a roof that overhangs the walls by **Overhang** all round.
  As the tower shears into a diamond those two faces stay parallel and the
  gables' tips keep their distance, so a rib joins the tips on vertical
  folds, and the roof, creased along its ridge, is stuck only to tabs on the
  rib's top. The walls' tops hold its halves up (whichever top holds each
  further open): square when the card is open, the halves let down flat
  against the walls when shut. Any tower can
  have one, square or not. The overhang is what stops it snagging as it
  closes.
* **Roof: Pointed** gives a square tower (the same distance along both
  walls; its corners needn't be square) a pyramid roof, **Roof Height**
  above the walls. **Overhang** gives it eaves: a second sheet stuck over
  each V-fold, grown out past the walls, cut square where the two sheets
  meet so that neither passes through the other (not on a cube's roof). The pyramid is two V-folds in the two corners of the tower
  that close to 0° as the card shuts (which is what V-folds fold flat at),
  hinged on the two top edges that meet there, with their creases rising
  to the apex over the tower's middle. In a side corner those are where the
  L meets the walls; on a crease, the tower's own corner and the L's inner
  one. Open flat the four faces meet in a pyramid; part-way they part along
  two hips; shut, they lie flat inside the walls.
* **Roof: Flat** is the same two V-folds with the apex only **Slope** above
  the edges: flat to the eye, but sloped enough that the creases know which
  way to fold (perfectly flat, a V-fold can go either way). Below 0 it's a
  shallow dish. **Below Top** sinks it inside the tower, a platform with
  the walls standing round it, cut into **Battlements**. At the top,
  **Overhang** sticks a second sheet over each V-fold, the same triangles
  grown out past the walls: a ledge all round the tower's top. It moves with
  the roof, so it folds flat with it (part-way, the ledge parts at the
  corners with the roof).
* The tower's tabs stop short of the roof's tabs, which glue inside the
  walls under the roof's edges, and under the battlements' notches.
* **Collar**: a balcony floor all the way round the tower,
  part-way up it (**Collar Below Top**, but above the castle's walls) or at
  its top. Each side's floor is hinged on the outside of its wall by a
  strip glued down the wall, and slopes up and out (**Collar Slope**: 0 up
  the wall, up to 80; never quite level, or it can't tell which way to
  fold) for **Collar Width**. At the two corners of the tower that close as
  the card shuts, the floors meeting there are one V-fold hung outside the
  corner, creased along the mitre: one L-shaped piece each. At the other
  two the floors stop **Corner Gap** (0.75 mm) apart on the mitre. As the
  card shuts each would pass through the other along a line turning about
  the tower's corner, so with **Slide Inside** one slides inside the other,
  its end curling (always the same way, just as far as it must at every
  opening right down to shut, easing back flat as the card shuts; no fold
  drawn there, it's a curl in the paper), or with **Notch**
  one is cut back so they never touch (a wedge-shaped gap when open). Any
  slope works, as long as it's the same both sides of the corner; the
  floors fold up flat against the walls above as the card shuts. Crease
  towers get one too.
  * **Railing**: a railing that tall stands on each floor's outer edge,
    upright like the walls as the floor turns, so it folds flat on it;
    **Battlements** cuts notches along its top.
  * **Shape: Tapered Top** turns it upside down (a box with a tapered
    top): from the top of the walls the floors lean up and in, at most
    half-way across the tower, in place of a roof; with a railing on top
    it's a smaller tower standing on the taper.
  * **Tiers** (with a railing): another collar hung on the railings' tops,
    and another on that one's, up to six: the same width and slope, each
    tier's tabs glued down the railing below. On a curling corner the
    railing runs right into the corner as one strip: it bends on the
    upright line where the curl starts, and is cut free of the curl's edge
    there so the curl can turn under it. Out, they step out like a
    pagoda's balconies; tapering in, each leans in as far again, so only so
    many fit before they meet in the middle (narrower, steeper floors fit
    more; Checks says how many). Battlements go on the top tier.
    **Alternate Out and In** turns every other tier the other way: out, in,
    out (or in, out, in), so the steps go in and out again. At the back left corner they lie over the tube's own closing
  tab: glue on glue is fine there.
* The castle wall is one strip, so it must fit on one print sheet (the
  Castle preset does on A4); for a bigger castle set the tube's **Strips**
  to 2.
* **Balconies Outside the Towers** (the **+** menu, with the castle
  selected) puts a balcony on the side wall beside each tower, as long as
  the tower and its floor level with the top of the castle walls, on
  arches, with an open railing.

![A castle tower with a collar in three tiers, railings and battlements, at
175, 115 and 55 degrees](images/collar_tiers.jpg)

### Pyramids, tents and roofs

See The Pop-Up Channel's [Tutorial 21](https://www.youtube.com/watch?v=jZDHbUhV6Ms).

![A hexagonal tower with a pyramid cap, a house with a ridge roof and a
pyramid, opening](images/roofs.jpg)

A pyramid's two sloping sides are glued to the same pair of strips as a
tube, and meet above the fold at an apex. Give it a **Ridge** and it becomes
a tent: a ridge as long as the base gives upright gable ends, a shorter one a
hipped roof. Each end is a pair of triangles creased down the middle above
the fold. Its bottom edge floats free, as in the book, and the ends fold flat
as the card shuts. **Front** and **Back Width** shape the ends just as on a
tube: as wide as the strip distance gives a flat end, wider points it out
(a hexagonal pyramid) or, Pointed In, tucks it in. A flat end can crease
either way as the card starts to close; Pointed Out sends the crease
outwards, Pointed In tucks it under.

Like a tube, a pyramid can stand on more than the card spine: set **Stands
On** and **Fold** to put it on a box fold (on top, in front or inset), up a
V-fold's crease or in front of one of its halves, or outside a cube's or
tube's wall. It is sized to fit when you pick the fold.

A tube can wear the same roof: set its **Roof** to *Pointed* and choose
**Roof Height** and **Ridge**. The roof is a separate piece whose tabs glue
inside the top of the side walls. **Overhang** gives it eaves along its two
sides: a strip stuck over the foot of each slope, running on down past the
wall (not at the ends). Lying flat, a roof adds its slope length to
the tube's height, and the checks warn if that runs past the page edge.

**Flat** roofs are two halves creased straight down the middle above the
fold. Tabs folded in off the tops of the side walls are glued underneath, so
the roof can **Overhang** the walls all round, like eaves.

![Flat roof with an overhang: Peak (top) and Dip (bottom) at 180, 130 and
80 degrees](images/flat_roof.jpg)

* **Peak**: the centre crease rises as the card closes and the halves stand
  up when shut. This adds the strip distance to how far the tube reaches
  out.
* **Dip**: the centre crease sinks into the tube and the halves tuck down
  inside the walls, so nothing extra sticks out. This needs walls at least
  as tall as the strip distance, and ends that don't point in.

### Angled box folds

**Angled Glue Lines** (in a box fold's settings,
or **Box Fold (angled glue lines)** in the **+** menu) turns the strip's glue
lines that many degrees, mirrored either side of the fold, so they run
toward the fold and meet it below the strip (positive: the box widens
upward) or above it (negative: it narrows). **Out From Fold** is how far out
they are at the strip's bottom; both sides mirror each other. The crease
meets them on the fold too, so the whole strip turns about that point and
its panels tilt into planes no square box fold reaches. The strip itself is
a plain band with its ends cut along the glue lines.

* **Creases: One**: one crease down the middle, like a box fold's.
* **Creases: Three**: two creases with a free middle panel between them,
  and a third (a valley) down the middle's centre. Open, the middle spans
  the gap like a shelf; closing, once the side panels lie flat on their
  pages, it folds down its centre like a V-fold, so it all lies flat shut.
  Without the centre crease it can't close (the shelf would push through the
  pages).
* **Crease Angle**: the angle on the strip between each glue line and the
  crease beside it. 0 (the default) makes it the glue angle (half of it with
  three creases), so the strip lies flat open and shut. Bigger and it stands
  up even with the card open flat, like a V-fold; smaller would tear, so
  Checks raises it.

**Tab Side** (under Glue Tabs) folds its tabs back under the strip (Inside,
the default) or carries them on past the glue lines (Outside), printed side
up, so they carry the art of the page they're glued on.

Slant, peaks, railings and 45° triangles aren't made on an angled box fold,
and a box layer or a tower can't be angled.

![Angled box folds with one crease (front) and three (behind), at 175, 115
and 55 degrees](images/angled_box.jpg)

### The basic box: a second spine

The box in the [360° pop-up book](https://www.youtube.com/watch?v=HKvsssZ9W0E) video.

![A box with a dipped roof and centre rib, with a V-fold and a step standing
on its roof](images/basic_box.jpg)

A tube with a *Flat* roof set to *Dip* is the basic box. The roof's
centre crease stays the wall height above the spine, straight up the middle,
and its halves stay parallel to the pages. So the roof works as a second card
spine:

* **Centre Rib** (mm along the fold, 0 for none) adds the central piece that
  holds the roof up. It is a doubled strip standing on the spine; each layer
  is glued to one page at the bottom and under the other roof half at the
  top.
* Choose the box's roof as the **Host** of a V-fold, box fold, box layer,
  mouth or cube, and it stands on the roof crease and opens with the roof,
  just as it would on the card. Box layers and mouths are cut into the roof
  itself.
* A peaked roof turns the wrong way to be a spine, so it isn't offered as a
  host.

### Carousels (stage sets)

As in the [360° pop-up book](https://www.youtube.com/watch?v=HKvsssZ9W0E) video.

![A five-stage carousel at 360, 300, 200 and 100 degrees](images/carousel.jpg)

On an empty scene, **Make Carousel** turns the scene into a carousel of
**Stages** (2 to 9, 5 by default). Each stage is a scene of its own and a
normal Pop-Up Pro card, with its own mechanisms, art, sketches and export.
Its pages are the background, and it opens to 360 / Stages degrees: 72 for
five. The carousel scene shows every stage's folded card turned round one
spine, and one **Carousel Open** control (0 to 360 degrees) opens them all.
**Edit** goes to a stage; in a stage, **Carousel**, **Previous** and **Next**
move around.

* **Frames** span the stage from page to page, glued down each side at
  **Depth** from the spine, with a centre crease that folds back as the
  stage closes. Their width is worked out from the stage count, so every
  frame pulls flat exactly when the stage is fully open. A new stage starts
  with a staging frame at the front and one floating frame behind it; add
  up to three floating frames from the Add menu. Frames go on an ordinary
  card too (Add > Frame, with no stage set selected): a layer across the
  card's fold, glued to both pages, that pulls flat when the card is open
  flat; each new one goes a little further in.
* **Floors** and **ceilings** are V-folds along the bottom and top edges of
  the pages. They lie flat when the stage is open and fold into the stage
  as it closes. Frames are cut back automatically to clear them. Floors and
  ceilings need three stages or more: at 180 degrees they would have to lie
  in the page planes the moment the stage starts to close. **Point** runs a
  floor's or ceiling's centre on past the front of the stage, as a pointed
  apron: shut, the centre crease lies on the page at half the stage angle,
  so it can go a long way (about 170 mm on an A5 three-stage carousel, 60 mm
  on five) before it would stick out. It is shortened, with a warning, if it
  would. Floors print with their art side up into the stage.
* **Corners**: where a floor or ceiling meets a wall is a fold too. Pick
  the floor or ceiling as the **Host** of a glued box fold, V-fold or cube
  and choose the **Wall** (left or right). Or select the floor and use the
  Add menu's corner entries. Box folds label their widths *Up Wall* and
  *Along Floor*. Their tabs may lie over the floor's own tab along the wall,
  glue on glue.
* **On a floor's or ceiling's crease**: from inside the stage that crease is
  a mountain fold. It opens from fully folded to flat as the stage opens, so
  boxes and cubes can't stand there, but V-folds can. A V-fold there folds
  flat over the crease as the stage shuts and rises as the floor flattens.
  Select the floor and use **Add → V-fold on its crease**, or tick **On the
  Crease** on a V-fold whose host is the floor. On a ceiling it hangs down
  into the stage.
* **A V-fold roof with the walls above cut off**: on a V-fold on the
  card's spine whose glue lines fall away from it (Glue Angle over 90),
  tick **Cut Away Background Above**. The background above its glue lines
  is cut off, so the V-fold stands over the stage as a roof or ceiling with
  nothing behind it. Your V-fold keeps all its own numbers; the Roof below
  does the same with the piece angle worked out for a level ridge.
* **Roof** (in the Add menu's stage section): cuts the background to a gable
  along two eaves lines falling from the spine, and glues a V-fold along them
  whose crease rises to a ridge. Its numbers are the V-fold's:
  * **Ridge Starts** (up the spine) and **Glue Angle** (the roof's slope,
    100° by default, just past level).
  * **Glue Length** (the eaves). They stop at the card's edge; the panel
    says where when you ask for more.
  * **Fold Length** (the ridge): how far the ridge reaches into the stage.
    Shut, the roof lies flat in the cut-away corners, so the ridge can only
    be as long as still fits the closed card. The panel shows that length
    and warns (it doesn't trim) when you go past it. To reach further,
    start the roof lower or make the slope steeper: from 145 mm up a
    three-stage A5 card at 100° it fits 84 mm, from 100 mm up 142 mm, and
    at 120° from 145 mm, 115 mm.
  * **Level Ridge** works the **Piece Angle** out so the ridge runs level
    into the stage at full opening; turn it off to set the angle yourself.

  Full-width eaves make a roof about 300 mm across, so shorten them or
  print it on A3. A roof can't open out flat (it would tear past about
  135°), so it belongs in carousel stages. Things can hang from its ridge:
  its crease is a host like any V-fold's.
* **Valley Floor** (next to the Roof, or **Upside Down** on a roof): the roof
  turned upside down. The background is cut away below two lines rising
  from the spine, and a V-fold floor glued along them dips to a valley that
  runs level into the stage.

![A three-stage carousel stage with a peaked roof over a gable-cut background,
fully open, part open and from above](images/roof.jpg)

* **The background as a roof, ceiling or floor**: in **Creases, Cuts and Holes**,
  **The background folds in** sets it with a few numbers:
  * **Ceiling → Peaked Roof**: the top of the background is cut apart at the
    spine and joined again by a **Join Tab**, a wedge along each side of the
    cut, glued back to back as a fin above the ridge. It folds in over the
    stage as a peaked roof. **Drop at Spine** is how far below the top edge
    the roof starts; **Crease Slope** sets the pitch of the eaves (-10°,
    just below level, to start); the join tab is worked out so the ridge
    runs level into the stage at full opening, and **Ridge Lift** raises its
    front from there (tipping it down past level would tear the paper).
  * **Ceiling → Hanging**: two creases rising from the spine to the top
    edge. The top of the background folds in and hangs down in a V. Cut
    from one piece of card, a fold into the stage can only hang like this
    (or flip out behind the stage), which is why the peaked roof needs the
    cut and the tab.
  * **Floor** is the ceiling upside down, with the same choices: a **V
    Floor** (rising to a V at the centre) or a **Valley Floor** (the peaked
    roof upside down), with **Rise at Spine**, **Crease Slope** and
    **Valley Dip**.
  * **Your own creases and cuts** (folded away underneath) is the free
    version: lines by their ends or **By Angle** (start, angle from straight
    up the spine, length), drawn or typed. Lines that ask for a shape the
    paper can't fold to (a cut that doesn't run along the spine, say) are
    left flat with a warning rather than solved.

  Mechanisms glued where the background folds away are flagged (their tabs
  hang off the page).

![A three-stage carousel stage: the background's top folded in as a peaked
roof (its fin just shows above the ridge), and a floor with a V-fold standing on
its crease](images/card_ceiling.jpg)
* **Joins**: *Glued* (default) makes each stage its own folded card. The
  back of each stage's right page is glued to the back of the next stage's
  left page. *Shared Page* prints each pair of neighbouring pages on one
  leaf, double-sided.
* Each stage stands a paper thickness clear of its neighbours, so glued
  pages sit back to back with Solid Paper on instead of passing through
  each other.
* Frames print the way up they stand, on A4 portrait by default in a stage
  (on a larger sheet of their own, with a note in the checks, when they're
  too big for it).
* Grease Pencil sketches show in each stage's own scene but not in the
  carousel view (a stage's sketches are tied to its rig, which a collection
  instance can't carry); painted art shows in both.
* **Export** (in the carousel panel) writes every stage's sheets, named by
  stage, plus a carousel page with the joins and building order. With shared
  pages, the leaf sheets replace each stage's card sheet.

### A card that stands part open (Opens To)

![A card that opens to 120 degrees, at 120, 80 and 40: a floor, a ceiling,
a low frame across the front and a box fold](images/opens_120.jpg)

Set the card's **Opens To** under 180° (90° or 120°, say) for a card that
stands part open, like a corner or a little theatre. Everything is then
worked out to be fully open at that angle: the **Open** slider and the
movement test stop there, and the card itself is the stage, as each stage
of a carousel is. The **+** menu offers **Frame**, **Floor** and
**Ceiling** straight *In the card*: a frame is Depth × sin(half the angle)
each side, so it pulls flat exactly as the card reaches Opens To, and the
floor and ceiling lie flat then too and fold up into the card as it shuts
(they need Opens To under 150°). Every other mechanism goes in as usual; a
box fold on the card's fold is square when the card is at 90°. Back at
180°, floors and ceilings are skipped with a warning (flat, they would
have to lie in the pages), and frames across the fold pull flat at 180°.

### Stage set in a card (a carousel stage as a V-fold)

![A stage set in a card at 180, 140, 100 and 50 degrees: arched staging
frame, two frames and a ceiling](images/stage_set.jpg)

**Stage Set** (Add menu) stands one stage in an ordinary card. Its
background is a V-fold whose halves are square to its back crease, glued
along their bottom edges at the **Glue Angle** either side of the fold. It
opens to twice the glue angle (120 degrees for 60) when the card is flat, and
its printed side faces into the stage. A new stage set comes with a staging
frame and one frame. With the stage set selected, the Add menu offers more
frames (up to three behind the staging frame) and a ceiling; the card itself
is its floor. Frames and the ceiling are sized to pull flat exactly when the
card is flat. The stage faces the top edge of the card; shut, its back
crease lies down the card from where it stands, and the checks say how far
up to move it if that would run off the bottom. Openings on its frames can
go *Through* to its background.

### Off-centre pop-ups: the Strap and V-fold glue folds

Most pop-ups straddle the card's spine. To stand one in the middle of a
page, give it a fold of its own that opens just like the spine:

* **Strap** ([Tutorial 9](https://www.youtube.com/watch?v=AMbeFT8L7oI)): a box fold
  with **Strap (lies flat)** ticked, so its two sides stay equal (one
  **Width Each Side**). Untick it for an ordinary box fold again. Open flat,
  it lies on the pages; its two glue folds are **gullies** off the centre,
  each opening exactly as the spine does. With the strap selected, the Add
  menu offers cubes, tubes, V-folds, boxes and stand-ups **on top** (the left
  gully) or **in front** (the right gully); move the gullies by changing
  the strap's Width Left and Width Right. **Peaks** creases the strip so it
  zig-zags into several peaks as the card closes, still one strip glued
  only at its ends: the plain strap's chevron, repeated smaller along the
  line between the gullies, so it still lies flat when open. Each **valley**
  between two peaks opens like a small spine: the Add menu offers cubes,
  tubes, V-folds and stand-ups there (**Fold**: *Valley*, **Gully** picks
  which, counted from the left). Evenly spaced and exact, so they don't
  break the way hand-drawn creases can. Flat open, a glued strip is shown
  resting on top of its glue tabs (allowing for both papers' thickness
  with Solid Paper), so nothing flickers where they meet. **Slant** runs the strap across the card at
  an angle: its creases stay parallel to the spine (they must), but one end
  sits further up the card than the other, so the gullies, and what stands
  in them, are offset diagonally. Box folds and box layers take a Slant too.
* **Rolled (glued in whole)**: a plain box fold (one peak, no slant) made
  as one loop of paper: past its glue lines the strip runs on along the page
  under it (the floor) and back up the other page (the wall), closing on a
  tab under its top. Make the loop up first, then glue its floor and wall
  in place, like a stand-up's rolled tail. **Tab Side** Outside instead
  folds a glued box's tabs out, away from it, carrying the page's art.
* **A V-fold's glue folds**: with a V-fold selected, the Add menu offers
  cubes, tubes, V-folds, glued boxes and stand-ups **in front of** its left
  or right half (the valley between the half and the page), and cubes and
  tubes **in the V** on its crease. A mechanism's **Fold** setting moves it
  between these afterwards, resized to fit.
* **Outside a cube's or tube's walls**: where a cube's front walls, or a
  tube's side walls, meet the page is a valley fold too. With a cube or tube
  selected, the Add menu offers cubes, tubes, V-folds, glued boxes and
  stand-ups outside its left or right wall; **Fold** moves them between
  the two.

### Asymmetric V-folds: carrying pop-ups off the centre

![An asymmetric V-fold leaning right, with a box and a stand-up on its own
crease](images/asym_vfold.jpg)

See [Tutorial 4](https://www.youtube.com/watch?v=N-mv6ePRNAc) and [Tutorial 29](https://www.youtube.com/watch?v=1OqP1pXhDUQ), and for raising pop-ups off-centre in general, [Tutorial 9](https://www.youtube.com/watch?v=AMbeFT8L7oI) and
[Tutorial 30](https://www.youtube.com/watch?v=eCq12WLoRx4).

**Add → V-fold (asymmetric)** gives a V-fold with a different glue angle on each
side. Its centre crease leans towards the side with the bigger glue angle,
and planes rise at unexpected angles. With **Fold Flat** on (the default), the
piece angles are worked out so the piece always folds flat in the closed
card: left piece angle = right glue angle + **Lean**, and right piece angle =
left glue angle + Lean. The panel shows the angles it uses. More Lean makes
steeper planes. Glue angles over 90° point the V-fold backwards (the same rule,
measured from the other end of the spine). Turn Fold Flat off to set the
piece angles yourself; the checks say if the paper would tear.

The V-fold's own crease is a spine in its own right, so what stands on it is
carried away from the card's centre. With a V-fold selected, **Add** offers a
glued box, a box layer cut into the piece, another V-fold, a mouth or a
stand-up **on the crease**. **Fold** → *On the Crease* and **Position**
place them. Its halves open like a little card as the card opens, and
everything on them follows. Boxes, box layers, mouths and stand-ups sit in the
angle between the halves. A V-fold sits on the other side of the crease, the
printed face, so V-folds stack outwards into a tower. Stand-ups and glued boxes can also stand in front
of or behind either half (above).

### V-folds glued away from the spine

Birmingham 18–20. The two pieces still meet at the spine, but their glue tabs
start some way out along the glue lines: set **Glued From** (mm along the glue
line from where it meets the spine). The piece is cut away between the tab
starts, so nothing near the spine is glued: the spine end is free to move and
the piece can sit over things glued close to the fold.

* **Arch Height**: how far up the centre crease the cut reaches (0 lets it
  follow the larger Glued From).
* **Cut Shape**: Straight, Round, Square (straight up from the tab starts,
  then straight across), Rounded Square (the same with rounded corners) or
  Pointed (a gothic arch). A curved or square cut leaves each half in even
  triangles (no creases printed between them), so it bends and unwraps
  cleanly.
* Fans and M-folds take **Glued From** too: a fan's hub is cut away, an
  M-fold's outer tabs start further out.
* **Uneven Sides**: each side its own **Glue Length** and **Glued From**
  while the angles stay symmetric. With Symmetric off, the two sides are
  separate anyway.

### A V-fold's bite

Birmingham 13–14. **Bite** (a plain V-fold or beak's settings) takes a wedge out of
the far end of the centre crease and sticks its edges together with a tab:
the end of the V-fold bends back into a beak. In card the halves curve;
here each side's end is a facet creased straight across its half from the
bite's point (**Bite Length** down the crease from its end) to the half's
outer edge, the book's creases F, and the two facets meet along the bite's
seam. **Bite Angle** is the angle cut out each side: wider bends it further,
and stops the halves opening so far; Checks says if the V-fold opens further
than its bite allows.

![A V-fold with a bite, at 175, 130 and 85 degrees](images/vfold_bite.jpg)

**Add a Bite Step** takes the bite on in further steps, for a rounder or
more hooked beak. Each step is creased straight across from where the step
before's seam reaches its **Length** (how far on from the step before's
crease), and its own seam turns a further **Turn** out from the last (the
first step is **Bite Length** and **Bite Angle**). Longer early steps and
sharper later ones curl the beak over into a hook; the V-fold's own angle
sets where it starts. Every step is a pair of flat triangles and quads, so
it stays low and foldable. Checks says if a step is too short for its turn
(its crease would cross the one before inside the paper: it gives the
shortest that works) or the steps run out of paper. It works on a beak
too (either half or both triangles): there the steps run towards the
point.

![A hooked beak: a bite in four steps (16, 13 and 11 mm on, turning 10,
12 and 14 degrees more), at 170, 125 and 100 degrees](images/bite_steps.jpg)

![A beak with a bite in three steps, at 170, 125 and 100
degrees](images/beak_bite.jpg)

### Reverse-fold tiers up a V-fold

Birmingham 32 and 33. **Reverse Tiers** (a plain V-fold, panels or beak)
turns the end of the piece back on itself: a muzzle that swings as the card
opens, a jaw, a long crooked neck. Each tier has:

* **At**: how far up the centre crease the tier's point sits (the first from
  the V point, later ones from the point before), in mm.
* **Left**, **Right**: the angle of the crease that runs out across each half,
  measured from the centre crease as it goes on up.

Past the point, the centre crease carries on bent by the difference between
Left and Right (equal angles leave it straight), and folds the other way.
That bend is worked out for you, so the piece still folds flat. One tier is
mechanism 32; two are mechanism 33's three tiers, and a third is allowed.

For the book's muzzle (32): Symmetric off, **Glue Angle** 70 left and 45
right, **Lean** 10, Fold Length 80, one tier at 40 with Left 90, Right 30.
Long tiers past the point can end up hanging below the page with the card
flat; the Checks panel says so, and shorter tiers or a bigger Lean cure it.

### 45° pleats up a V-fold

**45° Pleats** (a plain V-fold's panel: panels or beak, no bite) folds jack
in the box style pleats up its crease, the way an owl's chest or a rocket's
fins are made from one tall V-fold. Each pleat is a pair of chevron creases
across both halves, **Pleat Depth** apart: stiff paper can only bend a V at
a chevron by turning it inside out, so the band between the two creases
turns inside out (the jack's chest) and the V above it is the right way
round again, parallel to the one below and stepped. **First Pleat** is how
far up the crease from the V point the first one starts, **Pleat Spacing**
from one to the next, **Pleat Angle** each chevron's angle to the crease
(45: the jack's). **Forward** (one toggle per pleat) turns that pleat's
chevrons to point up (Λ), stepping the part above out towards you; off they
point down (V) and step it back into the V. A forward pleat above a back
one crosses it on the halves unless they are far enough apart; Checks says
how far. The first pleat has to clear the glue line.

Every part's crease is a fold to stand things on: put a mechanism on the
V-fold's crease and it sits on the part its **Position** falls in (the band
or the part above a pleat). Paste-ons go on any part.

![A V-fold with two pleats, at 175, 130 and 90 degrees](images/vpleats.jpg)

![A forward pleat, at 175, 130 and 90 degrees](images/vpleats_fwd.jpg)

### Arm behind a mask

Birmingham 75. **Arm Behind a Mask** swings a picture round in its own
plane as the card opens, a right angle from closed to open flat, its pivot
hidden. A **mask** stands off one page (**Hinge On**) as a layer parallel to
it, its tab B glued onto the other page **Hinge Size** (A) from the fold. A
small hinge joins it to its page: two A x A squares side by side, each cut by
a diagonal from its outer top corner to the middle of the bottom edge, with
a crease up the middle. Tab D glues the hinge to the page (**Pivot From
Fold**, F, to its fold); tab E onto the back of the mask. As the card
closes, the hinge folds up on its diagonals and the triangle beside tab D's
top corner (C) turns round that corner: the **arm**, glued on C, turns with
it. Open flat, the hinge lies flat; closed, it's folded flat.

**Hinge Lies Flat** picks the book's two hinges: **Open** lies flat with
the card open flat and folds up as it shuts; **Shut** is drawn back to
front (tab D nearer the fold, beside it), lies flat with the card shut and
folds up as it opens, so the arm ends its swing turned a right angle from
how it's drawn. **Swings** picks the way it turns as the card opens (anticlockwise turns
the hinge upside down, its diagonals meeting at the top); **Arm Points** its
direction open flat (0: straight out of the hinge's edge beside its pivot,
along C's edge; Checks says if the arm would run into the hinge as it
swings, or reach back over the fold as the card shuts).
**Arm Length** and **Arm Width** size it, **Mask Width** and **Mask Height**
the mask (0: just big enough to hide the hinge). Shape the arm and the mask
by erasing their art: a hand drawing a line, a door, a tail, a wiper. C
tilts up as the hinge folds; the arm is creased across where it leaves C
and bends there, sloping down to lie on the page at its tip, between the
page and the mask, as the paper does pressed between them. It goes on the
card spine or any glued mechanism's fold, like a box fold.

The mask's fold (where it leaves tab B) is a host too, like a box fold's
corner: put a box fold, V-fold, stand-up, cube, tube or pyramid there with
**Stands On** (or from the **+** menu with the arm selected), standing in
front of the mask.

Glue tab B, then the arm onto C, then tab D onto the page with the card
open flat, then tab E onto the back of the mask where it lands.

![An arm behind a mask, with a box fold in the mask's corner, at 178, 125
and 80 degrees](images/swing_arm.jpg)

![The hinge and the bent arm with the mask cut back, at 170, 125 and 80
degrees](images/swing_bare.jpg)

![The flat-shut hinge with the mask cut back, at 175, 140 and 105
degrees](images/swing_shut.jpg)

### Pull-tab flaps

A **Flap** is hinged to its page by a tab; a strip glued under it runs back
through a slit behind the hinge and under the page to the card's edge.
Pulling the strip lifts the flap over towards the pull, up to its **Lift**
angle. A flap only works with the spread open: its pull counts in full from
10 degrees short of fully open and fades out over the 20 before, so a
pulled flap folds back down before the card can close on it. The movement
test pulls every flap out and back in while the card holds open, and
**Keyframe Pull Test** keys one flap from where the card next holds open.
Each pulled or turned mechanism has its slider and that button at the top of
the Pop-Up panel, under **Open**.
The button shows red, with an orange swatch, when there's no pull test yet
or it's out of date (**Update Pull Test**).

* **Flaps** (up to 4) puts more flaps in a row along the same pull strip,
  **Step** apart (0: just clear of each other). Each has its own slit, and
  its own short strip glued on to the pull strip under the page, so they
  all lift together. They are never stacked: if they wouldn't fit before the
  edge at that spacing they're closed up (with a warning if they then overlap).
* **Delay** (101) makes each further flap start that much later in the pull.
  Its strip isn't glued to the pull strip: a neck passes through a window in it
  and a wider end folds out under it, so the pull strip slides past until the
  window's end catches it. The later flap's strip is glued nearer its hinge, so
  every flap still reaches the full **Lift** at full pull (the first flap's
  **Glue Point** moves out if the wait needs a longer pull). With a delay the
  pull strip is 18 mm wide, to leave strong paper beside the windows, so the
  flaps must be at least 20 mm wide. (The book does this with a pocket and a
  lever, which also lets the first flap stop while the second carries on; here
  the first keeps rising.)
* **Guide Strap and Stops** keeps a long pull tab straight and stops it
  being over-drawn: a strap, glued down under the page either side of the
  strip near the card's edge, and ears on the strip. The ears behind the
  strap meet it at full pull, the ears ahead of it at rest. Lay the strip
  in place first, then glue the strap over it between the ears (where to
  glue is marked on the reverse sheet). It needs some strip between the
  slit and the edge; Checks says how much if there isn't enough.
* **Deck Chair Flap** in the + menu: the strip is nearly as wide as the flap
  and glued halfway along it, so it stands up under the flap as a second
  plane.
* **In the gully**: pick a flap in **Stands On** for a V-fold, box fold,
  stand-up, cube, tube or pyramid. It stands in the gully between the flap
  and the page under it, the flap's hinge its spine (**Position** is
  measured along the hinge), and opens as the flap is pulled. It comes
  sized to the flap, to one side of the pull strip. A flap with something in
  its gully rests a few degrees up on it, and everything folds flat as the
  card closes. Things in the gully are glued in: cut-from-the-paper styles
  can't cut into the flap yet.

![Flaps, spread open, pull at 0, half and full: one flap, two on one strip,
and a deck chair flap](images/flaps.jpg)

![A V-fold and a stand-up in a flap's gully, pull at 0, half and
full](images/flap_gully.jpg)

### Slide (pull strip behind a window)

**Style** picks what the strip moves: **Behind a Window** (below), or **Riding
on Top**, **Knee**, **Growing Picture**, **Venetian Blind**, **Flip-over Flap** or
**Waving Arm** (at the end).

Birmingham 84. **Add > Pull Tab Mechs (19 styles)** cuts a window in a page and runs a strip under
it. The strip carries two pictures side by side: pulling it slides the second
into the window in place of the first.

* **Page**, **From Spine** and **Up the Page** place the middle of the window.
* **Window Shape**: Rectangle or Circle, sized by **Window Width** and
  **Window Height** (a circle's **Diameter**).
* **Windows Across** and **Windows Up** (Birmingham 85): up to 4 x 4 windows
  that change together. The sheet behind them narrows to the strip that pulls
  it, with a second strap across its far end. **Gap** is the space between
  windows (0 leaves just enough for both pictures).
* **Pull**: the strip leaves by the page's outer edge, its top or its bottom.
* **Travel**: how far it slides. 0 is just past the window, so one picture
  changes right over to the other.
* **Pull Tab**: how much strip sticks out past the edge when pushed home.
* **Thumb Notch**: a bite in the page edge to get hold of it, **Notch Width**
  across and **Notch Depth** in (0: half round).
* A **guide strap**, glued under the page either side of the strip, holds it
  up to the page. Ears on the strip meet the strap at each end of the travel.
  Lay the strip in place, then glue the strap over it (the reverse sheet
  shows where).
* **The pictures**: paint on the strip. The print sheet outlines where each
  picture goes: the one by the pull end shows first. Use the **Pull** slider
  to see each in the window.
* It works with the spread open, like a flap. **Checks** says if the strip's
  tail would reach the spine or if there's no room for the strap.

Make the strip from card, not paper, so it doesn't buckle when pushed. The
book folds it double: cut two and glue them back to back if yours is weak.
No backing sheet is made: glue a sheet behind the page, round its edges, to
hide the works.

**Riding on Top** (Birmingham 89) cuts a narrow slot in the page along the
pull. Two tongues cut in the strip fold up through it and out flat, one each
way, and a picture of **Picture Width** by **Picture Height** is glued on them.
It rides across the page as you pull. Fold the tongues up after the strip is
under the page, then glue the picture on.

**Knee** (Birmingham 90) uses the same tongues. The knee is a strip **Knee
Length** long and **Knee Width** wide with one end glued to the page and the
other on the tongues. It lies flat until pulled, then rises into a ridge.
**Travel** 0 pulls it half its length (a 60 degree rise).

For both, **From Spine** and **Up the Page** place the picture, or the knee's
moving end, before pulling.

**Growing Picture** (Birmingham 87) cuts a slit at **From Spine**, **Up the
Page** and feeds a second piece through it, glued on the pull strip
underneath. Pulling brings more of it out on to the page, so whatever you paint
on it grows. **Width** is across the piece, **Out at Rest** how much shows
before pulling. Set it below 0 and the piece starts out of sight and appears
part way through the pull (88). In card, a piece that starts hidden also needs
a small guide glued on the page and tucked into the slit, or its tip won't find
the way out; the add-on doesn't make one.

**Venetian Blind** (Birmingham 93) divides a picture into **Bands**, each with
a slit. Paint the first picture on the page. Pulling brings a slat out of every
slit at once to cover its band: paint the second picture across the slats.
**Pull** Up or Down gives level slats, Out to the Side upright ones.

**Flip-over Flap** (Birmingham 94) hinges a flap at a slot at **From Spine**,
**Up the Page**. It lies towards the side the strip leaves by and swings over
to the other side as you pull, showing what was under it. The flap goes on
through the slot as a 7 mm lever with a short link to the strip. **Turns** is
how far it swings. In card, the lever's end takes the strain: patch it.

**Waving Arm** (Birmingham 108) puts an arm through a slit at **From Spine**,
**Up the Page**, with its tail under the page caught on the strip. Pulling
swings it from one side to the other, upright half way, and against the pull.
**Arm Width** and **Arm Length** size the part you see; **Pivot to Strip** is
how far below the slit the strip runs (nearer swings further). In card, cut a
hole in a tongue on the strip and pass the arm's tabbed end through it.

Seven more styles work parts on paper hubs from the same strip. **From Spine**
and **Up the Page** place the main hub, **Pivot to Strip** how far the strip
runs from it.

* **Turning Picture** (105): a fan on a hub behind the page, seen through a
  window. Draw several pictures round the fan. **Disc Radius** sizes it,
  **Picture Width** the window.
* **Rocking Picture** (110): the picture is on the front, on a hub through a
  hole, with its arm behind.
* **Pull Bar** (106): a bar joins the strip to a picture on a hub behind a
  window, so it moves another way from the pull.
* **Drawn Through a Slit** (107): a bar pushes a picture out of a slit, square
  to the pull, and draws it back.
* **Several Arms** (109): a disc turned by the strip swings one to three
  **Arms**, each out through its own slit.
* **Swoop** (113): a curved picture cut with its disc comes round out of a slit
  that points at the hub. **Sweep Radius** and **Picture Width** size it.
* **Jointed Chain** (111): three pieces hinged end to end, both ends on hubs in
  the page and one end turned by the strip. **Limb Length** sizes them,
  **Spread** how far apart the two page hubs are (towards the spine). Or set
  the second hub (**Second Hub From Spine**, **Second Hub Up**) and the
  **First** and **Third Limb**; the middle one is made to fit. Checks says if
  that chain would lock.

Three styles need no pull at all: the card's opening works them. The strip is
glued on the other page, **Glue from Spine** out, dives through a slit on this
one, and is drawn in twice that distance as the card opens.

* **Automatic Strip** (116): the strip's end slides towards the spine.
* **Automatic Flap**: the strip swings a flap hinged at **From Spine** round by
  **Turns**: 90 stands it up, 170 flips it nearly right over.
* **Automatic Bow** (117): the strip draws in the free end of a piece glued at
  **From Spine**, which bows up. **Length** must be well over twice Glue from
  Spine.

An **Automatic Flap** can host: pick it in a V-fold's, box fold's, stand-up's,
cube's, tube's or pyramid's **Stands On** and it stands in the space between the
flap and the page beyond its hinge, flat while the card is shut and rising as
the flap swings. Keep it to one side of the strip (it's placed there for you),
and give the flap the width for it (60 mm or so). A **Paste-on** can also be
glued straight onto the flap, or onto the end of either automatic strip, which
carries it across the page.

**Woven Slide** (86): the strip comes up through one slit, runs along the top of
the page and goes down through a second, then out past the edge. **Showing** is
the stretch on top, **Strip Width** its height, **Travel** how far it pulls (up
to Showing, which swaps the whole picture). A wider head and a small side tab,
both under the page, stop it each way. The printed strip is marked with where
the two pictures go.

**Shutter Scene** (119) is pulled from both sides: a window in the page, two
shutters that slide apart, side walls that stand back to a deeper back panel,
and one to three **Layers** of picture bars hung through slots in the walls.
**From Spine** and **Up the Page** place the window's middle. The shutters are
behind the page; a tab from each comes up through a slit beside the window, and
those two are what you pull. Each needs room for one and a half window widths
plus 20 mm from the middle.

In card: hubs are shown as single discs, so cut each as a pair joined through
the hole, and cut the arm's end as a tab to pass through the strip's hole. The
parts are plain shapes to draw on or trim.

### Pyramid on a V

**Add > Pyramid on a V** (or a V-fold's **Shape**: Pyramid) is Birmingham 50: a
four-sided pyramid glued down by two neighbouring sides along a V. **Glue
Length** is a side of its base, **Fold Length** an edge from base to tip: short
edges give a squat pyramid, long ones a tall one. **Glue Angle** 45° keeps the
base square. One tab at the back joins it up.

### Pivots

A **Pivot** is a disc of card turning on a face: pick what it's **On** (the
card, or any mechanism) and which **Face**, and where its centre goes
(**Centre X** across the face from its middle, **Centre Y** up from its
bottom edge). A paper hub through a hole at the disc's centre holds it:

* **Hub with Cap**: a small disc glued on the face, two arms cut and scored
  in it folded up through the hole and out flat again on top of the disc,
  and a cap disc glued over them.
* **Paper Fastener**: four pac-men. Two, interlocked, are glued on the face
  under the disc, their tabs up through the hole; two more interlock on top
  and the tabs fold down and glue onto them. Stronger.

**Hub Size** sets the hub (the hole is a little over half of it); **Turn**
how far the disc turns at the end of its slider (negative: the other way);
**Handle** a tab sticking out of its edge to turn it by, pointing **Handle
Points** round from up; **Window** cuts a window part way out, so what's on
the face under it shows through as it turns. Like a flap it works with the
spread open: its **Turn** slider (and **Keyframe Pull Test**) turns it only
near fully open, and the movement test turns it and back. Paste-ons glued
on the disc turn with it; glued on the hub's top, they stay put.

**Wavy Edge** scallops the disc's rim, to make it easier to turn by hand.

**Behind the Page** (a disc on one of the card's pages) puts the disc and
its hub under the page instead, and cuts windows in the page over it: the
pictures on the disc pass across them in turn, a wheel chart. Turn it by a
**Handle**, or a wavy edge, reaching past the page's edge. It mustn't cross
the spine (Checks says so), and nothing can be glued onto its hub down
there.

* **Windows**: one to five, evenly round the axle.
* **Window Shape**: **Rectangle**, **Arched Rectangle** (its top and bottom
  curved about the axle, its ends pointing to it) or **Circle**.
* **Window Width** and **Window Height** (a circle's **Diameter**); an
  arched one's width is measured half way out.
* **Out From Axle**: how far out each window's middle is (0: a bit over half
  way to the edge). **Rotate Around Axle** turns them all together, in degrees
  from up.

* **Distances** (two windows or more): **All the Same**; **Stepped Out**, each
  window a **Step** further out than the one before (negative: nearer), so
  each shows its own ring of the disc; or **Set Each**, a distance for every
  window (0: Out From Axle).
* **Thumb Notch**: a bite, **Notch Width** across and **Notch Depth** in (0: half round), out of the
  page's nearest open edge, to turn the disc with a thumb. The disc must
  reach at least 3 mm into it.

Checks says when windows run into each other, uncover the hub or reach past
the disc.

![Two pivots: a hub with a handle and a window, and a paper fastener with a
paste-on, turning](images/pivots.jpg)

### Crossed faces (Birmingham 62-63)

A glued **Box Fold**'s **Cross Over** (mm) cuts its top and front as two
separate strips and runs each on that far past the front-top corner, so both
jut out in an X. **Join** says how they hold each other: **Half Slits** (each
slit half way across, slid together) or **Threaded** (a window in the top
strip; the front strip is narrowed where it passes, so fold its wings in to
push it through, then flatten them). It moves and folds flat exactly as the
plain box fold does; keep the crossing inside the page width. Only a plain box
fold (one peak, no slant, not rolled or in a tower).

### Flapping arms

Birmingham 65–66. **Flapping Arms** (the **+** menu with a V-fold or a box
fold selected) puts a slot through each face either side of its crease (the
V-fold's centre crease, the box fold's front corner), the same distance from
it (**Slots From Crease**, E), **Slot Length** (A) long and **Slots Up the
Crease** from its start. A back piece hangs behind the crease, its two
halves (**Back Piece Half**, G = H) creased in the middle; an arm comes out
through each slot and is glued to the back piece's end behind it, so the
faces and the back piece make a four-sided loop that changes shape as the
card opens, and the arms swing out. A longer back piece points the arms
further forward; it must reach across between the slots however far the
faces open (Checks says if not). A box fold's corner opens out flat with
the card, so there the back piece must be as long as the slots are far
from the corner (the + menu sets it so). **Arm Length** and **Arm Width**
size the arms; each has a narrow neck through its slot and a wider glue end
behind it. Shape the arms by erasing their art.

![Flapping arms through a V-fold (front) and a box fold (behind), at 175,
120 and 70 degrees](images/flapping_arms.jpg)

### A V-fold on top of a V-fold

Birmingham 21–22. With a V-fold selected, **Add → V-fold on Top (tabs A)**
sticks a second creased piece on top of it (**On Top** on a V-fold standing on
another's crease does the same). The lifting V-fold's top is cut to a point
along the glue lines, and its own tabs (the book's tabs A) fold over and
stick under the top piece, its crease right up against the lifting piece's.

* **Point Angle** (the book's B): between the lifting piece's crease and each
  side of its pointed top. It changes how far the card opens the top piece.
* **Top Piece Angle** (the book's C): on the top piece, between its crease
  (pointing down past the point) and where tab A sticks. Keep it larger than
  the point angle; near it the top piece stands up, larger it lies flatter,
  hanging level over the lifting piece at about 70–80°.
* **Below the Join**: the top piece carries on down its crease past where it
  meets the lifting piece (the book's D: a nose, a tail, a body).
* **Point Angle** over 90 makes a V-shaped top instead (mechanism 22): the
  lifting piece's sides rise above its crease, tabs A at their tops.
* A top piece can lift a third the same way (select it, **Add → V-fold on
  Top**).
* Depending on the two angles the top piece stands up, lies level or leans
  back: angles where it can't fold say so.
* It always sits at the very top of the lifting piece's crease. Keep it small
  enough to fold away inside the lifting piece (the checks say if it pokes
  through the card).

### The M-fold

Birmingham 28–29. **Shape → M-fold** on a V-fold: each half bends at a
point on its bottom edge, and past the bend a crease rises off the edge (D),
a small panel E sits between it and crease H, and the outer panel past H is
the only part glued down, along a glue line that bends at the same point
(C). The halves, the E panels and the outer panels ride between each other,
so each opening is solved and tabulated. The centre crease takes other
mechanisms like any V-fold's.

* **Glue Angle (B)** and **Piece Angle (A)**: as a V-fold's, with the piece
  angle the larger. **Glue Length to the Bend**: from the spine to the bend.
* **Angle D**: on the piece, at the bend, between the edge back towards the
  centre and the crease rising off it. The glue line on the page bends by
  the same angle (C = D).
* **Angle E**: the little panel between that crease and crease H. The outer
  panel's corner F matches it (E = F). Panel E is what makes an M-fold an
  M-fold and not a zig-zag (page 29): without it the outer panel can't
  move.
* **Free Angles** lets you set C and F yourself. The book's rule: change
  them together (if D = C + x then E = F + x).
* **Crease Length (D and H)** and **Outer Glue Length**: the creases' and
  the outer panel's glued edge's lengths. **Glued From**: the outer panel's
  tab starts that far along its edge.
* A new M-fold starts at Piece Angle 80, Glue Angle 60, D 120 and E 60,
  standing up. Some angle sets hold the card from opening all the way;
  Checks says how far it gets.

### Zig-zag folds

Birmingham 45–48. A V-fold's **Shape → Zig-zag**: instead of a V, each glue
line carries a wall standing straight up off the page, and faces zig-zag in
from the walls to a centre crease. Every crease is square to the bottom edge,
unless you lean the outer two (below).

* **Glue Angle** (as a V-fold's, measured from the spine going up; a zig-zag
  starts at 120, glue lines running down and out as the book draws them),
  **Glued From** (how far out along the glue line the wall starts) and
  **Glue Length** (the glued wall's width).
* **Faces Each Side**: 1 juts out like a V (mechanism 45); 2 or more make a
  concertina (48). **Face Width**, or **Uneven Faces** to give each its own
  width (mm, from the glued wall in).
* **Centre**: Juts Forward or Sits Back.
* **Lean** (mechanism 47; one face each side, on the card's spine): leans the
  two outer creases, mirrored about the centre one. Above 0 they close in
  towards the top and it works from flat to shut. Below 0 they flare out, and
  it holds the card a little short of flat (about 168° at -10, with the
  default sizes) because the centre would push under the page; the panel says
  where. To have it sit back instead of jutting forward, set **Glue Angle** to
  60 as well.
* **Bottoms**: walls on angled glue lines tip their bottom edges down towards
  the pages part way open. **Cut Lightly** (the default) trims them only
  where they'd dig in more than a few mm; **Cut to Clear** wherever they'd
  touch; **Leave Square** doesn't cut.
* Its centre crease takes other mechanisms, like a V-fold's.
* What sets the M-fold apart (page 29) is its angle E, between crease H and
  the glued edge; a zig-zag has no such crease.

### Multiple quadrilaterals

Birmingham 57. **Add → Multiple Quadrilaterals**: a back zig-zag glued by its
end walls to angled strips, a front strip across the spine, and a side piece
each side making a quadrilateral from the strip's far end round to the
back's crease, in line with the back's centre face.

* **Back, Outer Face** and **Back, Centre Face**: the back's two faces each
  side, from the strip to its crease and from there to the centre.
* **Side**: the side piece from the back's crease to its front corner; the
  side's other face (to the strip's far end) is worked out so the
  quadrilateral folds flat (the book's AB + BC = AD + DC).
* **Front**: each half of the front strip, side piece to centre.
* Heights for back, sides and front; the side and front pieces glue on with
  tabs at their ends.
* **Glue Angle**, **Glued From** and **Glue Length** set the glue lines and
  end walls as on a zig-zag; **Bottoms** as there too.
* The back's centre crease takes other mechanisms.

### Extra creases and cuts

See [Tutorial 7](https://www.youtube.com/watch?v=IkJAnmS-2ZE) and [Tutorial 22](https://www.youtube.com/watch?v=Ze9shENIBf4).

![Presets on a V-fold: reverse point, step, jaw and projection](images/creases.jpg)

A V-fold's piece can carry extra fold lines and cuts, set under **Creases
and cuts** in the **Creases, Cuts and Holes** panel with the V-fold
selected. Lines are measured on the piece itself:
**X** across from the centre fold (the left half is negative), **Y** up the
centre fold from the V point, in mm. Mark the left half and keep **Mirror**
on to copy each line onto the right half; turn it off for one-sided cuts.

**+** offers a line to set by numbers, or a book shape scaled to the piece:

* *Reverse Point* (5, angles A): two creases and a cut; a point folds forward
  out of the V.
* *Step* (5, lengths B): creases parallel to the centre fold and a cut; the
  top steps back.
* *Folded Top* (5, angles C): creases from the centre fold up to the top edge;
  the top folds over.
* *Jaw* (9 and 10): creases from a point on the centre fold out to the sides.
  The centre fold turns from mountain to valley there and the top planes
  swing as the card opens. Two V-folds facing each other make the chomping
  mouth.
* *Projection* (6): a cut that starts and ends on the centre fold, on one
  half only. The fold isn't scored between the ends, so the shape stays
  flat with the other half and juts out past the fold.

To draw your own, use **Draw Creases** or **Draw Cuts** on the flat layout.
Creases are straightened end to end, and cuts keep their shape (arrows,
horses, trees). Then press **Add Drawn Lines**. Line ends within 1.5 mm of
the centre fold, an edge or another line snap onto it.

**Fan** (a V-fold Shape): a pleated fan glued along its two end edges on the
glue lines, like a hand fan opened between the pages. Its paper reaches
**Spread** degrees round (180 is a semicircle), more than the gap between
its glued edges ever is, so the pleats are what make it fit: every pleat is
a small V-fold, its valleys spread evenly across the plane of the two glue
lines and its ridge standing out just far enough. Shut, every sector lies
flat against the next; open, it fans out evenly and never quite flat.
**Stand** sets how far its middle rises out of the plane of its two glued
edges when the card is open, like a V-fold's crease (0 lies along that
plane, 90 stands straight up); as the card shuts the pleats collapse first
and the middle then lies down with them. **Pleats** sets how many ridges,
**Radius** its size and **Glue Angle** where its edges are glued. A hole
cut where the pleats crowd together at the V point (an arch, say) makes it
easier to fold in real paper. If Spread is
less than the gap at full opening, the checks say it would tear.

The **+** menu's *Fan Pleats* and *Concertina Pleats* add creases to an
ordinary V-fold instead, with **Concertina** to fold them (below).

**Concertinas and fans.** Several creases side by side (a concertina, or
creases fanning out from the V point) leave the paper free to fold more
than one way: nothing in a V-fold forces them to fold at all. They settle
the way paper does, sharing any folding out evenly with both sides alike,
and lie flat when the card is shut or open flat. Set **Concertina** (under
the list, once there are lines) to pre-fold them: they pleat, alternating
mountain and valley, most where the piece stands half open, and open out
again with the card. Too much pleat for the piece can poke through the
card; the checks say where.

How the regions move (the same on every piece):

* A region cut off by creases turns about its crease. Its part of the fold it
  shares with its neighbour must still meet that neighbour, so the two turn
  together. This is solved for every open angle and driven in the rig like
  the other folds.
* A region joined only across a fold rides flat with the piece on the other
  side (a projection, a battlement). If it touches more than one fold, it
  stays with the card, and the other folds are cut.
* A shape cut right out (a closed cut) is a hole.
* Creases that cross, or parts hanging from other folded parts, are solved
  together. Every crease and fold edge they share has to stay closed.
* Line ends within 1.5 mm of a corner (the V point, where a fold meets an
  edge) snap onto it.
* The print shows the new creases (mountain or valley) and cuts. The usual
  checks apply: a jaw too big for the card is flagged as poking through.
  The checks also flag a crease with nothing to fold against (usually a
  mirror left off) and a line that doesn't reach an edge, cut or other line.

### Creases and cuts on boxes

See [Tutorial 5](https://www.youtube.com/watch?v=BvF15GfYwVc), [Tutorial 6](https://www.youtube.com/watch?v=9xRj1-OUX64) and [Tutorial 7](https://www.youtube.com/watch?v=IkJAnmS-2ZE).

![A box layer with battlements, a doorway and a tower with a spire; stand-ups:
a picture on a bridge with a small one in front, a flying carpet with a figure
on it](images/castle_standups.jpg)

Box folds and box layers take creases and cuts the same way. Here
**X** is measured from the box's front-top fold (negative over the top,
positive down the front) and **Y** along the box from its end. **Mirror** flips
a line end to end. Score lines never cross cut lines, and cut lines begin and
end at score lines: a cut that leaves a fold and comes back to it makes a shape that stands with the panel across the fold.

* *Battlements*: notches along the front-top fold. The merlons stand up above
  the top with the front.
* *Pointed Tower*: a tall pointed shape cut into the top from that fold; it
  stands up like a spire. Put it on a box layer stacked on top for the castle
  keep.
* *Inset Step*: two creases and two cuts across the front-top fold. That part
  folds in.

Doors and windows live in **Creases, Cuts and Holes** (an opening on the box's
front, cut out or as a door flap); older cards keep their Doorway lines.

Each preset is one shape however many lines it has, and shows in the list
as one row: open it (the triangle) to see and edit its lines one by one.
With the shape (or any of its lines) selected, **Flip Across Fold** mirrors the whole shape to the other side of
the fold it starts from (a spire cut down into the front instead of up into
the top, so it juts forward), **Turn** rotates it about its centre, and
**Move X / Y** shifts it. The lines keep their own numbers underneath. The
same settings work on V-fold presets and on single lines.

Curved or irregular outlines work too: draw the cut with **Draw Cuts** from
one fold to another. On a box layer, **Draw Creases** and **Draw Cuts** work
on the card itself, over the box.

### Quadrilaterals

Birmingham 54-56. A box fold whose sides are longer than a plain one's: it
still lies flat when the card shuts, but with the card open flat it stands
out on a point. **Add > Quadrilateral**, or set **Longer Sides** on any glued
box fold (0 makes it a plain box fold again).

* **Width Left** and **Width Right** are where its glue lines are, out from
  the fold. **Longer Sides** adds the same length to both of its sides, so
  left glue line + left side = right glue line + right side (the book's
  A + B = C + D) always holds. The panel shows the two sides' lengths.
* Equal widths give the symmetrical one (no. 55).
* Shut, it reaches out its two widths plus Longer Sides from the spine;
  Checks says if that is past the page.
* On a V-fold's crease (select the V-fold, or pick it in **Stands On**) the
  V-fold lifts it clear of the page (no. 56).
* Paste-ons, extra creases, cuts and openings work on its faces. Nothing
  stands on its folds yet, and peaks, slant, arches, railings, rolled and
  45° triangles are left to plain box folds.

### Parallelogram stand-ups

See [Tutorial 5](https://www.youtube.com/watch?v=BvF15GfYwVc).

A picture held off the background by a small bridge. Seen from the side it is
a box fold (background, bridge, picture, floor), but the picture is its own
piece, as wide and tall as you like, and the bridge is a separate strip glued
to its back. **Picture** sets which way it faces:

* *Upright*: the picture stands parallel to the background on a foot tab glued
  to the floor. **Bridge Height** is where the bridge meets the background and
  the back of the picture (the book's A). **Out From Back** is the bridge's
  length (B).
* *Upright, Rolled Tail*: picture and bridge in one piece, easier to fit when
  it's small or in a tight space. The picture's paper runs on below it: back
  along the floor to the corner (glued down), up the background to **Bridge
  Height** (glued), out again as the bridge (**Out From Back**) and down onto
  the picture's back as a tab. It rolls up into a small box behind the
  picture's foot. **Tail Width** is how wide the tail is.
* *Flat*: the picture lies parallel to the floor (the flying carpet), glued to
  the background along its back edge and held up by a leg. **Height Above
  Floor** is E and **Leg Out From Back** is F.

**Picture Width** and **Picture Height** (or **Depth**) size the picture; it
runs up the fold from where its bridge or leg starts. Shape its outline by erasing the art in Texture Paint
(Creases, Cuts and Holes), the way the family and the dog are cut out in the book
(Texture Paint is hidden for now, since v0.60).
Stand-ups stack: with one selected, **Add** offers *Stand-up in Front*, which
uses the picture as the background (the dog), and *Stand-up on Top*, which
sits on a flat picture against the background (the figure on the carpet).
Boxes and V-folds can sit on a stand-up's folds too.

![Two stand-ups in front of a V-fold, each held off one of its halves by a
bridge](images/vfold_standups.jpg)

Stand-ups can also stand **on a V-fold**. With a V-fold selected, **Add** offers
*Stand-up in front* or *behind*, on the left or right half. That half is the
picture's background and the page is its floor, so the picture stays
parallel to the half as the card opens. *In front* stands on the page outside
the V, and *behind* stands inside the V. **Out Along Glue Line** sets where it
sits along the half's glue line, measured from the V point. Glued boxes can
stand there too.

### 45° folds: Platform, Rising Sheet, Double 45°, Jack in the Box, triangles

A **45° fold** (Birmingham, *Pop-Up!*, pp. 66–69) is a small V-fold whose
glue lines are square to the fold it sits on and whose two piece angles are
45°. As the corner it sits in opens, it unfolds, and at 90° it stands as a
solid triangle, a gusset: the corner can't open any further. Put in a
corner that should end up square, it props it square when the card is flat.
Both mechanisms below put them in for you (each 45° fold is its own small
piece, listed under the mechanism's name).

* **Platform (45°)** (mechanism 80): a strip glued down along two strips
  parallel to the fold, **Out Left** and **Out Right** from it, rising on
  two legs (**Leg Height**) to a top that folds in a valley as the card
  shuts. The legs stay square to the line halfway between the pages and
  each half of the top stays parallel to its own page, so the valley rides
  at the leg height right above the fold whatever the two Out distances:
  with them unequal the platform stands off the centre (the book: "doesn't
  have to be centrally placed"). **45° Folds** puts one in each leg's outer
  corner (*One per Leg*, at the front end), at *Both Ends*, or *None*;
  **45° Fold Size** is the length of their glue edges. Other mechanisms
  stand on the platform's top: pick it in **Stands On** (positions along it
  are up the card, as on a box fold).
* **Rising Sheet (45°)** (mechanism 81): a single sheet standing on the
  fold, half way between the pages, held up by a 45° fold on each face
  (front left, back right). Its foot is glued down by two tabs, the front
  half onto the left page and the back half onto the right. **Sheet
  Height** and **Width Along Fold** size it; shape it into a tree or
  flowers by erasing its art. **Slotted Cross Piece** (the **+** menu or
  the sheet's own panel, with the sheet selected) is the book's second
  version: a piece standing square across the sheet, the two interlocked by
  2 mm slots (the taller piece slotted from its foot, the shorter from its
  top), held by a 45° fold at its foot, so it can rise past the sheet. Each
  is a mechanism of its own, standing on the sheet: **Position** along the
  sheet from its middle, **Height**, **Width**, **Foot Size** (0: half the
  width, so its feet grow with it), **Feet** (both pages, or one: the slot
  holds the rest) and **Slots Meet At**. Add as many as you like; Checks
  says if their feet overlap on a page. A sheet with cross pieces has no
  45° folds of its own. Glue the feet down first, then the sheet's tabs
  (which skip the slots that run up from its foot). Older files' cross
  pieces become these when opened (or with **Make Separate Cross Pieces**).
  The sheet and its cross pieces are laid out on the sheet standing up,
  their height up the paper.

  A rising sheet is a host too: pick it in **Stands On**, then **Sheet's
  Side** (the corner where it meets the left or right page) and **On Its
  45° Fold** (on that side's 45° fold's crease instead). Box folds, box
  layers, V-folds, mouths, cubes, tubes, pyramids, stand-ups, platforms and
  arms behind a mask stand there.

  So is a slotted cross piece: with one selected, **On What's Selected**
  adds a box fold, V-fold, stand-up or cube in the corner of one of its 45°
  folds, where the cross piece meets the foot glued on the page (**Which
  45° Fold**: left or right; **Position** up that crease from the fold).
  The foot and the cross piece are triangles there, so keep things small.

  ![A V-fold in a cross piece's 45° fold, at 175, 130 and 90
  degrees](images/cross_host.jpg)

  ![A box fold and a V-fold in the corners of a rising sheet, and a box
  fold on its 45° fold, at 175, 120 and 70 degrees](images/on_riser.jpg)

  ![A rising sheet with one wide cross piece in front, and one with two
  behind (the small one on its left foot only), at 175, 115 and 55
  degrees](images/slotted_sheet.jpg)
* **Box with Ends** (mechanism 82): a box glued to one page only (**Page**),
  one wall rising from the fold itself. Both its feet are on the same page,
  so a 45° fold from the other page pulls it up: the box lies flat on its
  page until the card is half open, then rises, and stands square when the
  card is flat. **Closed Ends** fills each end with two more 45° folds, in
  the two corners that close as the box flattens, cut along the end's
  diagonal; one face of each is part of the box, the other has a tab (onto
  the page, and inside the far wall). **Length Along Fold**, **Width** and
  **Wall Height** size it. **Tuck Flaps** adds the book's two small flaps
  (C and D) on each end's diagonal, that tuck behind the triangles across
  it so no gap shows when it's open; they're bent a little inward so they
  stay behind as it moves (while an end is still closing they lie in front
  instead, never through it). **Far Tab** glues the far wall's long foot
  tab outside the box, or folded back under it.

  ![Boxes with ends, on the right page (both ends closed) and the left (one
  end), at 175, 135 and 95 degrees](images/box_ends.jpg)

The rest use the other kind of 45° fold: one whose glue angle and piece
angle are both 45°. It lies flat while its host is flat and its crease
rises off the host's fold as the host closes, so it moves the most when
the card is nearly shut.

* **Double 45° Fold** (mechanism 77): an arms piece glued down by the two
  triangles either side of its centre (the hole there keeps the shut card
  thin), with a 45° fold above the centre and one below: as the card closes
  both arms rise, one leaning up the card and one down it. A **top piece**
  joins their tips, glued on diagonally (the upper arm's right half, the
  lower arm's left), and twists round as they rise. **Arm Width**, **Arm
  Length** (centre to tip) and **Top Piece Length** (F to H) size it; the
  top piece must be longer than both arms together, or it can't arch over
  them. Open flat, the top piece is an exact tent over the arms, and its
  fold at G stays a ridge all the way shut. Stiff paper
  can't do the twist, so on screen each half of the top piece bends and
  twists from its tip to its centre fold G; it prints as the one piece with
  the fold at G.
* **Jack in the Box** (mechanism 79): a figure on two pairs of 45° folds cut
  into the top of a V-fold's crease, the V-fold its body. With a V-fold
  selected, Add puts the figure on top of it, as big as its halves allow;
  otherwise it puts in a V-fold for it too. (Or pick the V-fold in **Stands
  On**.) If its chest's folds would run off the V-fold, Checks says so. As the card closes the chest leans back into the V,
  the arms (out past the chest's sides) swing round in front of it and the
  head rises off the chest. **Fold Spacing** (Birmingham's G) is the
  distance between all its parallel lines: from the crease to each side,
  between the two folds' points, and from the arms' bottom edge to their
  top; **Arm Reach** is how far the arms run past the sides; **Position**
  is how far up the crease the arms start. Draw the figure, and erase its
  art to shape it.

  **Jack in the Box (flat body, 78)** puts the same figure on a body of its
  own: Fold Spacing wide each side of a crease along the card's fold, lying
  on the pages and glued down by strips folded under at its sides (C and
  D), **Body Below the Arms** long. The chest lifts off the pages as the card
  closes. The book's arms run straight out past the strips; stiff paper
  there would turn down through the page as the chest lifts (it bends on
  paper), so here they rise from the chest's folds at 45 degrees: arms up.

  ![A jack on a flat body, at 175, 130 and 90 degrees](images/jack_flat.jpg)
* **45° Triangles** on a box fold or box layer (mechanism 74): a pair of
  small triangles cut into the corner where the box's top meets its front,
  at its **Top**, **Bottom** or **Both** ends; they swing up out of the box
  as the card closes. **Triangle Size** is how far down the crease they
  reach, and **Triangle Angle** each fold's angle to the crease (45: they
  reach as far out along the edge as down the crease). Stick moving pictures
  on them: fish leaping, arms and legs thrown out.
* **Turning Disc** on those triangles: a disc lying on the box's **Front**
  (or **Top**), centred where the pair meets on the corner, turned by a
  small L-shaped piece glued to the other face's triangle. Held flat on its
  face, it turns in its own plane as the card opens and closes, through twice
  the Triangle Angle (60: a third of a turn); reverse it by putting it on
  the other face. **Disc Radius** sizes it. With triangles at both ends the
  box carries two: **Add > Turning Wheels (on a box fold)** sets one up as a
  pair of wheels, ready for a car body pasted on the front; **Turning Disc
  (on a box fold)** a single disc for a face, a dial or a steering wheel.
  The L piece prints as one strip of card: one leg glued on the triangle
  up the centre crease, the other straight out under the disc from its centre, the strip bending round the
  corner between them. Untick **Show the Disc** to leave the disc off: the
  L piece's leg behind it still turns, and paste-ons glue on it or on the
  disc.

  ![The L piece with the disc hidden, at 170, 130 and 95
  degrees](images/disc_hidden.jpg)

  ![A turning disc, at 178, 130 and 90 degrees](images/turning_disc.jpg)

  ![Turning wheels, at 178, 130 and 90 degrees](images/turning_wheels.jpg)
* **Square on the Fold** (**Add > 45° folds**): the 45° triangles turned
  inside out, so they pop forward instead of away. A square of card glued
  flat across the fold, creased on both diagonals and along the fold: the
  triangles left and right of the centre glue to the pages, and the top and
  bottom triangles, each creased down its middle on the fold, stand up as
  two V-folds facing each other, their points meeting at the centre, as the
  card closes. Flat when the card is open flat. **Width**, **Height Above
  Centre** and **Height Below Centre** size it (a square, both heights half
  the width, folds best); **Triangles**: top and bottom, or one of them.
  **Slit the Right Triangle** cuts the glued right triangle across from the
  centre, as the book does, so the square folds flat with the card. Glue
  flowers, faces or petals on the standing triangles with paste-ons.

  ![A square on the fold, at 175, 130 and 90 degrees](images/xfold.jpg)

### Lily bouquet (cone flowers in a dome)

**Add > Flowers > Lily Bouquet** puts seven cone flowers on a hexagon
across the fold: a centre flower with six round it, like a bunch of lilies
seen from above. Each flower is cut from eight segments of a circle (a
square folded in half three times, if cutting by hand): one segment is cut
away and the next is the glue tab that closes it into a cone, leaving six
petals. The cone is creased between the petals; each petal bends where it
splits from the cone and again halfway along (it curves, it isn't creased),
which is how the paper takes up the stretch and squash. No petal passes
through its neighbour's: each stays on its own side of the petal pairs glued
together between the flowers. Neighbouring flowers are glued at their petal tips, back to back,
the two petals standing together; the outer petal of the west flower is
glued by its tip to the left page and the east flower's to the right page,
and nothing else touches the card. Shut, every flower folds in half along a
line parallel to the fold and the whole bunch squashes flat; opening, the
pages pull those two tips apart and the flowers open into a dome.

**Flower Size** is each flower's radius laid flat, **Petal Split** how far
out the petals split from the cone, **Petal Width** how wide they are (each
stays inside its eighth of the flower), **Glued Tips** how much of each
glued petal's end is glued (30 to 50% of its length; bigger takes the
strain better), and **Spread** how far from the fold
the two outer tips are glued, as a share of the flower size (1.45 to 1.75):
further pulls the bouquet open wider (1.618, the golden ratio, to start).
**Spine Petals** is the length of the
four petals that lie along the fold, two at each end, as a share of the
others (75% to start): at full length their tips catch in the crease as the
card opens, so go shorter if yours still do. **Position** is where its
centre sits along the fold. Paper flexes, so the movement is worked out
opening by opening as the least bent shape that keeps every join together
and stays between the pages; if the joins have to strain far (more than
a sixteenth of the flower size), Checks says so.
Working out new settings takes several seconds, so it happens in the
background: while you drag a slider the bouquet shows the nearest settings
already worked out (Checks says it is still working), and the card updates
by itself when it's ready. Each movement worked out is kept in the .blend,
so reopening the file is instant, and the default bouquet comes ready made.

The pattern is one flat piece per flower, its glue tab (closing the cone,
behind its north-west segment) and each glued petal tip marked: the tips
glued to the pages have guides on the card, and the tips glued back to back
have markers on the reverse sheet; the assembly list says which flower's
tips glue to which. Make up each cone first, then glue the flowers together
tip to tip (the centre row first), squash the bunch flat, glue its west tip
to the left page, and close the card to glue its east tip to the right.

![A lily bouquet, at 175, 130 and 90 degrees](images/bouquet.jpg)

### Force field (a dome of hexagonal tubes)

**Add > Flowers and domes > Force Field** builds the bouquet's dome from
hexagonal tubes instead of flowers: seven short tubes on a hexagon across
the fold, a centre one and six round it, every pair of touching outside
faces glued flat back to back, like paper honeycomb. Each tube is a little
narrower at the card end than at its open end, so as the card opens and the
honeycomb is pulled open the tubes fan out into a dome of hexagons. The
west tube's west face and the east tube's east face are glued to the pages
by a tab along their bottom edges; shut, every tube squashes flat along a
line parallel to the fold and the whole cluster flattens.

**Rings** is how many rings of tubes surround the centre one: 1 makes 7
tubes, 2 makes 19, 3 makes 37 (the end tubes of the middle row are the ones
tabbed to the pages). **Tube Width** is each tube's width across its flat
sides at its wide end,
**Tube Length** its length along its corners (about half the width looks
right), and **Dome Curve** how much narrower each tube is at the card end
(as a share: more makes a rounder dome). **Spread** is how far apart the page
tabs are glued: 1 opens the tubes to regular hexagons with the card flat,
less leaves them squeezed, more stretches them. **Page Tabs** fold **Out**,
away from the tubes, or **In**, under them; **Tab Size** is their depth.

With 3 rings the dome is wide, and flat hexagons can't cover a round one
evenly: the two tubes the pages pull take most of the squeeze. Keep **Dome
Curve** low (about 0.08 or less); a warning says when they're badly out of
shape. In card, the creases want to spring shut and only two tubes are pulled,
so a big force field may rest partly closed: crease each fold both ways before
gluing, and use heavier card for the pages than for the tubes.

The pattern is one curved strip of six faces per tube, with its glue tab
(closing the tube, behind its north-west face); the faces glued together
have markers on the reverse sheet, and the assembly list says which tube
glues to which. Make up each tube, glue them into the cluster (the centre
row first), squash it flat, glue the west tube's tab to the left page and
close the card to glue the east tube's to the right.

![A force field, at 175, 130 and 90 degrees](images/forcefield.jpg)

![Two rings: 19 tubes, at 175, 130 and 90 degrees](images/forcefield_rings.jpg)

### Paste-ons (cards glued on any face)

**Add > Paste-on** glues a piece of card flat onto one face of anything (a
paste-on, to tell it from the art drawn or painted on the paper itself): with
a mechanism selected, onto it; otherwise onto a page. **Glued On** and
**Face** pick the face (a box's top or front, a V-fold half, a cube's wall,
a 45° triangle, a page; build once first so the faces are listed), **Side**
the front or back of it. **X** and **Y** place its bottom left corner (X
across the face from its centre, Y up from its bottom edge, either may be
negative); **Width** and **Height** grow it from that corner; **Turn** turns
it about the corner. It can reach past the face's
edges: on a box fold's front it stands up with it, a stand-up with no
bridge of its own. On the double 45°'s top piece it bends and twists with
the paper. It prints as its own piece; draw on it, or erase its art to shape
it.

On a box with **45° Triangles**, **Paste-ons on them: Left / Right / Both**
glues one on each triangle of each pair, laid out by **Pictures**: *Along the
Crease* (the default: each picture's bottom edge on the box's crease from
the box's edge in, reaching out across the box's face, so it swings up out of
the box with its triangle) or *Out Past the Edge* (standing on its triangle,
reaching out past the box's top or bottom edge, the leaping fish). Either
works at both ends of the box, mirrored. Near flat, pictures out past the
edge rest on the page, which Checks may note.

### Slotted pieces (Birmingham 59-60)

**Add > Slotted Piece** puts a piece of card out through a slot in a face of
another mechanism: with a mechanism selected, its front (or first face).
The piece is glued down on a page by a sticking strip; as the card opens
and closes the slot rides along the piece, so it juts out of the face at an
angle that changes with the face. **Through** and **Face** pick the face the
slot is cut in (build once first so the faces are listed); **Slot X** and
**Slot Y** place the slot's middle (X across the face from its centre, Y up
from its bottom edge); **Width** is the piece's (the slot is 2 mm wide and
2 mm longer than the piece is wide); **Juts Out** how far it reaches past
the face with the card open. **Glued On** picks the page its strip is stuck
to, **Strip From Spine** how far out (nearer or further changes the angle it
juts at, as the book says), **Strip Width** the strip's.

The slot runs along the line the face turns about, seen from that page: on
a box fold's faces (they turn about lines along the spine) the slot and the
strip run along the spine; on a V-fold half (the book's ears through a
head) they run along the crease the half is glued down by, so its piece
must be glued on that half's own page. A face that doesn't turn about a
line on the page asked for can't carry a slotted piece there: Checks says
so. The piece is made as long as it must be to stay in the slot all the way
shut (Checks says if it had to be lengthened). Draw on it, or erase its art
to shape it.

**Upright** (mechanism 64, jutting arms): above 0, the piece rises that far
from its strip, creases, and runs out through the slot as an arm. Strip,
upright, arm and face make a four-sided loop, sized so it folds flat. It
works when Upright suits the slot's distance from the strip (start a little
under **Strip From Spine** plus the slot's height; the Checks panel gives the
distance if it can't). For a figure with two arms behind a V-fold, add one
Slotted Piece through each half, each glued on that half's page.

**Slot Runs: Up a V-fold Half** (mechanism 61, the train out of a tunnel):
the slot runs up the half, **Slot From Crease** out from the centre fold, and
the piece stands on a strip in front of the V. Its strip is aimed at the
point where the slot's line meets the half's glue line, so the piece turns
about its strip without bending. **Strip Turn** is the strip's angle from the
spine, going down the page; **Strip Starts At** how far along it from that
point; **Strip Length** the piece's foot. Keep the slot well out from the
crease (30 mm with the default V-fold): closer in, the part behind the slot
pokes through the other side, and Checks says so.

**Slot Runs: Sawing Blade** (mechanism 120): a toothed blade glued on a page,
**Glued From Spine** out, passes through a slot in a face of a box fold. As the
card moves the slot slides along the blade, and its teeth rattle on the little
tongue of card left standing in their way at the slot's end. Glue the page nearest the face, or try the other:
Checks says when it hardly saws. Cut the blade from a double thickness.

![A slotted piece out through a box fold's front, at 150, 90 and 40
degrees](images/slotted.jpg)

![Ears out through slots in a V-fold's halves, each glued on its own page,
at 150, 90 and 40 degrees](images/slotted_ears.jpg)

### Holes and shaping (every mechanism)

![Stage 1: an arched staging frame, a perforated frame and a window through
to the background](images/stage_holes.jpg)

The **Creases, Cuts and Holes** panel gathers everything that cuts or creases
the paper, in three fold-away sections: **Openings** (windows, doorways, door
flaps), **Creases and cuts** on the selected mechanism or on the **Card**
(the switch at the top of the section; the card's own include the
background folding in), and **Draw by hand** (creases, cuts and holes drawn
on the flat layout, then added or cut). Holes painted with Erase are cut
from the Artwork panel, under Erase the Paper. Openings work the same on every piece: the card, any
mechanism, roofs, ribs, frames, floors. Holes are cut into the paper itself,
so they show in 3D and print as cut lines:

* **Openings**: rectangles, arches, ovals, triangles (point up; Turn
  points them another way), **Window Panes** (four panes, two by two, with
  a bar between) and **Round Corner** (an inverse arch: the box's top right
  corner less a quarter ellipse; put that corner on a corner of the paper
  and it rounds the corner off: it runs off the paper's own edges, but stops
  short of a fold; Turn for the other corners), with **X (Across Page)**, **Y (Up Page)**,
  **Width** and **Height** sliders, cut in any piece (**Cut In** lists them
  all). X is measured from the piece's centre fold, Y up from its bottom.
  **Face** puts it on one face of the piece instead (a box's top or front,
  a cube's or tube's wall, a V-fold half): X across that face from its
  centre, Y up from its bottom edge, and the hole is kept inside the face so
  it never cuts through a fold; **Cut Across Folds** lets it carry on over
  the face's folds onto the faces beside it (a gate through a tower's
  corner, an arch across a crease). On a box, up is towards the fold the
  panel hangs from: a door in the front stands on the floor (on a tower's
  wall, up the tower). Add Opening with a
  box fold or box layer selected starts with an arched doorway there.
  **Turn** rotates the opening about its centre (a diamond window, a
  sideways arch).
  **Cut**: *Hole* cuts it right out; *Door Flap* cuts every side but one,
  which is creased as the **Hinge** (Left, Right, Bottom, or Top for a
  rectangle; doors are rectangles, arches or ovals, the other shapes cut
  as holes), and the door swings out of the printed side as the card opens,
  to **Opens To** degrees when it is fully open and flat when it shuts. Door
  flaps work on every piece: the card, V-folds, box folds and box layers,
  cubes, tubes and castles, stand-ups. A side-hinged door needs to stand a
  few mm off a fold below it, or it scrapes the paper there (the checks say
  so); hinged on the floor fold of a box front, it lies flat on the floor.
  **Through** carries an
  opening:
  * *Everything Behind*: every frame behind it and the background, lined up
    as seen from the front when the stage is fully open (on the background,
    it is stretched to match the angled pages).
  * *Next Stage*: on a background page, the neighbouring stage's page that
    is glued back to back with it, so a doorway leads from one stage into
    the next.
* **Painted**: Artwork panel, **Erase the Paper** (*Erase Paper* starts
  Texture Paint with the brush rubbing the paper see-through instead of
  painting colour; **Erase** turns it back to painting). Erase inside a
  piece for a hole, or up to its edge to change its outline (round a
  V-fold's corner, cut a jagged skyline). The see-through areas show on the
  model straight away; **Cut Painted Holes** traces them into smooth cut
  lines, so what you see is what prints, and ✕ drops them. With **Cut
  Automatically** on (off by default) that happens by itself each time you
  stop painting and before every export. This is also the way to perforate
  a staging frame.
* **Drawn holes**: **Draw Holes** turns the view to look straight down on the
  flat layout and starts a red Grease Pencil layer over it. Draw closed
  outlines on any piece, across a fold if you like. They are cut at the next
  rebuild (**Cut**). **Keep** fixes them onto their pieces and clears the
  strokes, so they stay put if the layout is rearranged; **Edit** puts them
  back as strokes. Holes sketched on panels in v0.10 are folded in by Keep.
  **Done Drawing** (in the panel and the 3D view's header while you draw)
  goes back to Object Mode and the view you had, leaving the strokes to cut
  later. Draw Creases and Draw Cuts have it too.

Drawn strokes not yet kept (holes, and creases and cuts waiting for Add Drawn
Lines) move with the piece they were drawn on when the layout is packed
again, so they never jump to a neighbouring piece.

Overlapping holes join together. Painted islands left inside a painted hole
stay as paper. The checks warn if a hole cuts all the way along a fold, for
example erasing across the line where a V-fold half meets its glue tab,
since that piece would come away.

### Flap and the Pull control

The flap is glued down by a tab along its hinge. **From Spine** and
**Position** are where the hinge starts; its **Width** runs on from there,
away from the spine (a hinge across the page) or up the card (one along it). A strip is glued under the
flap at the **Glue Point**. It runs back through a slit in the page, behind
the page, and out past the card edge as a pull tab. Pulling it lifts the
flap, which swings over towards the side you pull. Gluing the strip close to
the hinge lifts the flap furthest for the least pull.

Each flap has a **Pull** slider (0–1) and **Keyframe Pull Test**, separate
from the card's Open slider, so you can animate both. The pull test starts at
the current frame and uses the movement test's Opening, Hold Open and Closing
times for pulling out, holding and pushing back in. The checks warn when the
strip would run across the spine, or the pull tab is too short for the travel.
The strip runs behind the page, so glue a backing card behind it, leaving the
edge open where the tab comes out.

### Stacking: Stands On and Fold

Every mechanism **Stands On** something: the card spine, or another
mechanism. On a box, **Fold** picks which of its three folds:

* **On Top**: on the box's top, against the back panel (a step up).
* **In Front**: on the floor, against the box's front (a step forward).
* **Inset**: pushed into the box's outer corner. Its folds reverse (valley
  in the middle, mountains at the sides) and it opens inside the box, which
  makes doorways, windows and recesses.

Boxes stack as deep as you like, and V-folds and mouths can sit on a box
fold too. With a box selected, the **+** menu has *Inset Box Layer*, *Box
Layer on Top*, *Box Layer in Front* and the glued equivalents, which add
straight onto it. Whenever you pick a host and fold, the mechanism is
resized to half the host's panels and centred on it, so there's paper left
round it to read as a step or a recess. Each mechanism's warnings show under
its settings. Cut-in mechanisms (box layers, mouths) need both sides of the fold
to be one piece of paper: any fold of a box layer, or the inset fold of a
glued box. Glued mechanisms can go anywhere.

**Stands On** lists only what the selected kind can stand on, and picking
from it starts on a fold that works (a box layer or mouth on a glued box
starts Inset, or in a valley of a strap with several peaks; on a V-fold, on
its crease). The **+** menu, with a mechanism selected, offers what goes on
it. What stands where:

| Stands on | Fold | What can stand there |
|---|---|---|
| Card spine | | Everything |
| Box fold, strap, box layer, tower | On Top, In Front, Inset; a strap with several peaks has **Valley**s (pick one with **Gully**) and no Inset | Every kind but a jack in the box. Box layers and mouths only where the fold is one piece of paper |
| Stand-up | On Top, In Front, Inset | Every glued kind (no box layers, mouths or jack) |
| V-fold (panels, beak, asymmetric, M-fold) | On the Crease; In Front or Behind, Left or Right | On the crease: box folds, box layers, V-folds, mouths, cubes, tubes, pyramids, stand-ups, the jack in the box. In front of or behind a half: stand-ups, box folds, cubes, tubes, pyramids, V-folds |
| Zig-zag (the shape or the mechanism), multiple quadrilaterals | Its centre crease, the only one | As a V-fold's crease, without the jack |
| Cube, tube | Outside the Left or Right wall; Roof Crease | Box folds, V-folds, cubes, tubes, pyramids, stand-ups. A tube also takes towers up its inside corners (a round end has none) and, with a flat roof that dips, anything on the roof's crease; a cube with a dipped lid (on a strut or not), anything along the lid's crease from the front corner |
| Platform | The valley in its top | Every kind but a jack in the box |
| Rising sheet | The corner with the Left or Right page, or that side's 45° fold's crease | Box folds, box layers, V-folds, mouths, cubes, tubes, pyramids, stand-ups, platforms, arms behind a mask; its cross pieces |
| Arm behind a mask | The mask's fold, by tab B | Box folds, V-folds, stand-ups, cubes, tubes, pyramids, platforms, arms behind a mask |
| Floor, ceiling (in a stage) | The corner with the Left or Right wall; V-folds also **On the Crease** | Every glued kind |
| Stage set | | Its frames, floor and ceiling |

Nothing stands on a fan or on an angled box fold. A V-fold, cube or double
45° on a stand-up's folds has no short formula to follow, so its folds are
sampled like a tower's.

![Stacked boxes, inset, beak and mouth](images/stacked.png)

Rules of thumb the checks enforce: a V-fold's piece angle must be at least
its glue angle, or it tears before the card is flat; a box on the spine must
have height + depth within the page width; nothing may stick out of the
closed card or poke through a page; glue tabs and cut-outs on the same paper
must not overlap; and a tab must not land on a hole.

### Align

Tick the box beside each mechanism in the list to pick it (**Same Fold**,
**All** and **None** pick quickly); the active one is always included, and
is what the others line up with. Open **Align** under the list:

* **Along Fold** lines up mechanisms that share a fold: their **Start**,
  **Centre** or **End** along it, or **Distribute** them with equal gaps.
  Picked mechanisms on different folds line up with the others on their own
  fold. Extents come from the built card (where each one's paper actually
  lies along its fold, part open), so any kind lines up with any other.
* **Whole Card** lines them up the card (**Bottom**, **Middle**, **Top**,
  **Up** to distribute), and flaps across their pages, measured out from the
  spine, so a flap on the left page lines up as the mirror image of one on
  the right.
* **To** picks the reference: the **Fold / Card** itself (the default: the
  ends of the fold, or the card's edges and spine; Distribute then leaves
  the same gap at the ends), the **Active** mechanism, or the span of the
  **Selection**.

Things riding on a mechanism that moves go with it. Frames, floors,
ceilings, roofs and tethers stay where what they stand in puts them.
Anything that would run off its fold or the card is reported. One undo
step, one rebuild.

### Plan View

**Plan View** (under Checks) looks straight into the card part open, down
the line halfway between the pages, with everything squashed flat along
that line and drawn see-through, each mechanism in its own colour (or each
panel). Where pieces overlap the colours stack up darker, which makes it
plain what lies in front of what in a busy build, a stage set especially.
**Open** sets the angle (or follow the card's own Open slider), **Depth**
how much depth is kept, **See-through** the X-ray opacity. It works on a
carousel stage too. It is for the viewport only: renders and exports never
see it, and turning it off puts your view, shading and opening back.

**Show Clashes** (on by default) draws bright magenta lines, on top of
everything, where two pieces of paper actually pass through each other at
that opening, and lists which mechanisms clash (or one passing through
itself). Hinges, folds lying on a page and glue tabs under what stands on
them don't count. Turn the Open slider (or follow Open while you scrub the
Movement Test) to find where a clash starts.

### Visibility

Each row of the Mechanisms list has an eye: click it to cycle **Normal**,
**Wire** (outline only) and **Hidden**. The eye menu beside the list has
**Show All**, **Isolate Selected** (everything else hidden) and **Others
as Wire**. It is for the viewport only, on the folded card and the flat
layout: renders, prints and exports always show everything. Draw Anywhere
paints straight through a wire or hidden mechanism onto the paper behind
it (to paint the mechanism itself, set it back to Normal).

## Artwork that stays on the paper

Everything is one mesh, **Pop-up Card**, deformed by **Pop-up Rig**. Its rest
shape is the print layout, which you also see as **Pop-up Layout** (same
mesh, no rig). So:

* **Draw Anywhere** (Grease Pencil, below) is the way to paint the card:
  what you draw is painted into the paper. **Erase the Paper** (a fold-away
  section of the Artwork panel, since v0.74) is the one Texture Paint tool
  back in the panels: **Erase Paper** rubs the paper see-through (round a
  drawing, to shape a piece, for holes), with its brush's size and
  strength, **Cut Painted Holes** and **Cut Automatically**, and **Done
  Painting**. *Painting colour with Texture Paint (Paint, Paper / Layer,
  described next) stays hidden from the panels since v0.60; it's described
  here for files painted before.*
* **Paint** turns painting on and off: Texture Paint on the card just as it
  stands (folded, flat open, anywhere in between), and back to Object Mode.
  It is in the Artwork panel and the 3D view's header, for a quick touch-up.
  The paint goes into **Pop-up Art**, the paper itself (a UDIM image, one
  tile per piece, tile 1001 the card). **Erase** switches the brush to rub
  the paper see-through, for holes and trims (see Creases, Cuts and Holes), and
  is switched back when you stop painting. The folded card and the flat
  layout are the same paper: while Paint is on, whichever is under the
  pointer is the one you paint, switching between strokes, so you can
  paint either without stopping.
  * **Colour** and **Brush** fold out under Paint while you paint:
    Blender's colour, size, strength and blend.
  * **Colour history**: every colour you paint the card with is noted,
    newest first, under **Colour**. Click one to paint with it again.
  * **Paper / Layer** shows when the paper's material has another image on
    it, such as a paint layer you've set up yourself: what the brush paints
    into. The Layer button shows the layer's name; *Paper* is the one for
    holes.
  * Rebuilds wait while you paint, so the card never changes under the brush.
* **True Colours While Painting** (on by default): in Texture Paint the paper
  shows its art unlit (EEVEE and Material Preview; Solid views show flat
  texture colours) and the view transform is set to Standard. What you see
  is then exactly what is in the art and what prints, so colours picked off
  the screen with the eyedropper match the ones you painted. Under the usual
  AgX view and lighting, a re-sampled colour comes back duller and darker
  each time. Your view transform and shading come back when you leave
  Texture Paint.
* **Paint layers of your own.** Pop-Up Pro is self-contained and calls no
  other extension, but any layer setup you make on the paper's material
  works with it: paint through the **PopupArt** UV map so layers line up
  with the print, and put them into the paper's colour, over its art, so
  they're lit like the paper and render in Cycles too. The brush finds the
  layers' images (inside node groups as well) for *Paper / Layer*, and
  painting the folded card or the flat layout reaches them either way.
  Holes and trims still come from the paper (Erase works on it). A layer
  stack set up as flat *paint over* colour on top of the shaded paper shows
  unlit (and only in EEVEE): **Light the Paint Layers** (under Paint) puts it
  in the paper's colour, keeping every layer and image. The flat colours of
  True Colours only ever show while painting; one left behind is put back
  to the lit paper when the card rebuilds or the file opens.
  Then **Bake Art for Print** flattens
  whatever the material shows into **Pop-up Print** for the export. The bake
  works on temporary copies of the layout and its materials, so your
  materials and render settings are never changed. It guards against two
  things that print the wrong colours (the same guards as Papercraft Pro):
  * Some Blender builds skip decoding sRGB image textures in Cycles, so
    painted art bakes pale while the viewport shows it right. Each bake
    checks, and on such a build bakes from linear copies of the paint.
  * Materials that colour through an emission path (layer setups often
    do) bake black as a base colour; the bake then takes the emission.

  The bake never uses the lighting, and neither does painting (True
  Colours) or the export: the scene's sun and shadows only show in the
  viewport and in renders.
* **Images on pieces** (Artwork panel): **Image on a Piece** puts an image
  file on the selected mechanism's piece (any piece, from its menu);
  **Image on the Card** puts it on the card itself: Front is the inside
  (the scene's background), Back the outside cover. It is fitted to the
  piece's face (**Fit**, **Fill**, **Stretch**, or **Wrap Around**, the
  default on cubes and tubes: round all their walls, back ones included;
  **Repeat** puts copies side by side, 4 for one on each wall of a cube), then **Move X / Y**, **Scale**, **Turn** and
  **Opacity** adjust it like a UV transform: it shows at once on the folded
  card and while painting, and nothing is painted into your art, so you can
  keep adjusting. Change its piece from the menu beside the piece name.
  **Metallic** makes the image shine like foil in renders (gold or silver
  lettering) only where it is, the paper round it staying matt; it
  catches the light best with the *Studio* render look. Prints are
  unchanged.
  * **Front** images print with the art; the export places the original
    image at full resolution, clipped to its piece (Bake Art for Print leaves
    them out so they aren't printed twice).
  * **Back** images print on the sheet's reverse page, mirrored so they line
    up when printed double-sided and read the right way round on the back.
  * **Cut Where Transparent**: the image's see-through parts are cut out of
    the paper (holes inside, or a new outline where it reaches the piece's
    edge), the same way as painted holes: a PNG with a transparent
    background cuts the piece to its shape.

  For a cutting machine, export **Cut Lines Only** and **Crease Lines Only**
  (or **Cut + Crease**) with Dashed Folds off. **Glue Areas** (Crease and
  Cut + Crease) also outlines where each tab glues, in blue on its own layer:
  set that colour to Draw with a pen, or a light Score. To print with the lines, or
  with outlines only over the art, use **Print** or **Art + Cut Lines**.
* **Draw Anywhere** (Grease Pencil; step by step in
  [sketching.md](sketching.md)): draw with any Grease Pencil brush on the
  folded card at any opening or on the flat layout, across folds, with the
  colour (an ink, or a colour of your own), size and strength right in the
  panel. **Put on the Paper** or **Done Drawing** paints the strokes into
  the paper itself: every point onto the paper under it, then each piece's
  strokes rendered flat, straight down, into its tile of the art. They show
  on the folded card and the flat layout alike, lie flat on every fold and
  print with the art. Points off the paper are left out. (Texture Paint is
  hidden from the panels for now: Grease Pencil is the way to paint.)
  While you draw, **Whole Strokes While Drawing** shows the strokes in
  front of the card: a Grease Pencil stroke is a row of little pictures
  that always face you, so on paper seen at a slant the paper would cut
  through them (a stepped, shadowed look). They go flat onto the paper
  when you're done either way.
* **Ink Layers**: the strokes are kept as well, on a hidden object
  (**Pop-up Ink Layers**), and the paper shows a picture drawn from them,
  so nothing is baked in for good. New strokes go on the layer with the
  dot; **+** adds a layer. Each layer has a name, an opacity, an eye (show
  or hide), up and down (layers higher in the list are drawn over those
  below) and **×** (remove it and its strokes). Hiding, reordering,
  adding and removing redraw the paper; after changing an opacity (or a
  layer's tint or blend, in Blender's own layer settings) press **Update
  Paper**. So you can draw, test the movement, and carry on drawing or
  change what you drew, as often as you like.
  **Edit Ink** lays every layer's strokes out on the flat layout, seen
  straight down, as they print, with the paper bare meanwhile: move,
  reshape, erase or add to them with any Grease Pencil mode and tool, then
  **Done Editing** puts each point back on the paper under it (a stroke
  moved onto another piece is split between them; points moved off the
  paper are left out) and redraws the paper. Strokes belong to their piece
  of paper, so they stay put when you add mechanisms and the print layout
  moves. Art put on the paper before 0.81 has no strokes to edit: it stays
  as paint underneath the layers.
* **Sketch on Panel** (under **Lines on One Panel**): pick a panel and press
  the button.
  It makes a layer on **Pop-up Sketch** parented to that panel's bone, sets
  the stroke placement to *Surface* and turns the view to face the panel.
  Strokes ride along as the card moves and survive rebuilds, and export as
  vector paths.
* **Part Materials** (render only): pick a part and choose **Own
  Material**: *Metallic* (foil), *Glossy*, *Glow* (lit from within, for
  windows and stars) or *Paper* (to set up yourself). The part gets a copy
  of the paper material, art and all, with those settings, so metallic
  lettering keeps its colours; Metallic, Roughness, Coat and Emission show
  right there, and the material is an ordinary one to edit in the Shader
  Editor. The rest of the card stays paper. It's set by a Geometry Nodes
  modifier (*Pop-up Part Materials*) between the rig and Solid Paper,
  so rebuilding or resizing keeps it. **Back to Paper** undoes it. Prints and exports are unchanged. With
  **Whole Mechanism** (the link button, on by default) one material goes on
  every part of the picked part's mechanism (both halves of a V-fold, every
  wall of a cube) but not its glue tabs; turn it off for a single part. A
  single part's own material wins over its mechanism's.
* **Outside tabs carry the art** (as in Papercraft Pro): a glue tab whose
  printed side faces out where it's glued (a V-fold, box fold, strap or cube
  with **Tab Side** Outside) shows and prints the art of the part it glues
  onto, where it lands, so it disappears into the picture. Painting on the
  tab paints the card under it; Bake Art for Print and the SVG export put
  that art on the tab's own outline. An inside tab (folded in under its
  piece) lies back side up: with **Reverse Sides** on, the reverse sheet
  prints the part's art on that back, where it lands.
* **Editing shapes**: edit the Layout object in Edit Mode (cut an arch into
  a box front, round the top of a V-fold) and the folded card follows. A
  hand-edited card stops live rebuilding; **Rebuild** resets the shapes.

## Export

**Export PDF** puts every sheet (reverse sheets and the assembly page
included) into one PDF, each page exactly its sheet's size in millimetres,
so it prints at **100% / Actual Size** with nothing to import or scale; with
a carousel it holds every stage. **Export SVG Sheets** writes one SVG per
sheet instead, for editing in Inkscape or Illustrator. Both use the settings
below; with a *Lines* content setting the PDF holds those lines.

The **Export** panel (also shown in the file dialog) sets:

* **Content**:
  * *Print*: art, glue guides, labels and every line.
  * *Art + Cut Lines* (`_art`): art outlined by cut lines only, with no fold
    lines, guides or labels over the art.
  * *Cut Lines Only* (`_cut`), *Crease Lines Only* (`_crease`), *Cut +
    Crease* (`_lines`, creases red so they import as their own colour layer):
    plain solid strokes for cutting machines, with no art or text. For a
    Cricut, export Cut and Crease separately, upload both, set the crease
    file to *Score*, and attach them.
* **Colour Tabs**: glue tabs are paper white unless you tick this and pick a
  colour.
* **Bleed** (mm, off by default): the art runs that far past each piece's
  outline so a slightly-off cut doesn't show white.
* **Lines**: *Default* (black cuts, red mountain dash-dot, blue valley
  dashed), *Custom Colour* (one colour at your opacity, e.g. white at 40%
  over dark art), or *No Lines* (kept as hidden layers).
* **Line Width** in mm, and **Dashed Folds** (turn off for cutting machines,
  which treat each dash as a separate cut).

Sheet 1 is the card; loose pieces are nested onto further sheets by their own
shapes, turned a quarter at a time where it doesn't matter which way up they
are, with at least 4 mm between them. Each SVG
has Inkscape layers for art, sketch, glue, guides, valley, mountain, cut and
labels. Folds and slits are read from the actual mesh, so hand-edited
outlines print as edited. Glue guides (dotted) are drawn on whichever piece
each tab glues to.

Some tabs glue to the back of a piece, for example a roof's tabs inside a
tube's walls or a flat roof's tabs under the roof. Their guides are kept off
the art, and with **Reverse Sides** on, those sheets get a mirrored
`_sheetN_reverse.svg`. It shows faint outlines of every piece, the glue
markers, and labels reading *BACK of ...*. Print it on the other side of the
sheet (double-sided: flip on the long edge for portrait sheets, the short
edge for landscape), or hold the sheets up to the light and trace the
markers. Pieces that have markers on the back say so in their label.

![A sheet of roof pieces and its reverse](images/reverse.png)

**Assembly Page** (`_layout.svg`) shows the open card with each part's glue
footprint shaded and numbered, plus a parts list: which sheet each part is
on, and what its tabs glue to.

![Assembly page](images/assembly.png)

| Card sheet | Stacked layers sheet |
|---|---|
| ![](images/sheet1.png) | ![](images/stacked_sheet.png) |

## How it works

* `core/model.py`, with a module beside it for each family of mechanisms
  (`core/vfolds.py`, `core/tubes.py`, `core/collars.py` and so on), solves
  each mechanism as rigid panels on a *host*: a fold
  between two panels whose opening always equals the card's. Every box
  fold makes three new hosts. A box is a parallelogram (each panel stays
  parallel to one side of its host). V-folds, beaks and both jaws of a
  mouth are V joints: the crease is the unit vector making the piece's
  fixed angles with both glue lines, on the branch that reaches into the
  host's gap.
* Extra creases and cuts split a mechanism's panels (and, for a box layer,
  the card round it) into regions (`core/folds.py`, a constrained
  triangulation). Where two panels meet, the edge counts as a fold if they
  stay together as the card opens, and as a slit if not. Regions that turn on a crease are
  solved together so their shared fold edges meet. The solution is continued
  degree by degree from a reference pose and driven by tabulated curves.
* Cut-in mechanisms carve their outline out of the host paper (convex
  pieces), so you can stack them.
* Each hinge's angle is written as a Blender driver on the bone's
  `rotation_euler[1]` (YZX order, so a constant offset can sit in X and Z).
  Box folds are linear in the open angle; V-folds use
  `atan2(b,a) ± acos(d/√(a²+b²))`, where a, b and d are helper properties
  driven by the open angle (Blender caps expressions at 256 characters).
  All are simple expressions, so the rig works without enabling Python
  auto-run. The formulas are checked against the solved geometry at every
  build.
* The open angle is the `pop_open` property on the rig (degrees).
* Align (`core/align.py`) measures each mechanism from the solved model, not
  its sliders: its panels at the set-up angle, mapped into its host's
  spine-style frame, give where it starts and ends along its fold. It moves
  Position (and a flap's From Spine), solves again and measures again until
  everything sits where it should, then rebuilds the card once.
* Plan View is a Geometry Nodes modifier, last on the card and off in
  renders: every vertex moves along the line halfway between the pages until
  only a sliver of depth is left, and each face takes a colour from its
  mechanism (the `pop_mech` face attribute) or panel (`pop_panel`).

