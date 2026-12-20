# Character sheet — animated cartoonish host

The visual identity of every video: **animated, flat 2D cartoonish** —
never photorealistic, never a real person's face. Two hosts alternate
between videos; within one video the host never changes.

Copy the host block **word for word** into every image and clip prompt.
Consistency comes from repeating the exact description, not from a
photo reference (a photo reference pushes photorealism and can pull in
a real face).

## Host 1 — black coat + glasses

```
Flat 2D cartoon animation style, bold clean outlines, cel shading.
A young Indian college-student man, clean-shaven, short black hair,
black-rimmed glasses, plain black coat over a dark t-shirt.
Friendly, serious expression. Vertical 9:16 composition.
```

## Host 2 — curly hair, neon studio

```
Flat 2D cartoon animation style, bold clean outlines, cel shading.
A young Indian college-student man, clean-shaven, curly black hair,
no glasses, dark jacket. Neon-lit studio background in blue and
purple. Friendly, serious expression. Vertical 9:16 composition.
```

## Scene prompt shape

```
<host block, identical every time>. <setting>. <one clear action>.
<emotion>. No text, no logos, no watermark, no real faces,
no photorealism, no 3D render.
```

For moving clips, generate the still scene first, check it, then
animate it with one simple camera/action instruction (slow push-in,
hand gesture, head turn). One action per clip — complex motion
garbles hands and faces.

## Consistency check (every frame, before delivery)

- Same host throughout: hair, glasses (or none), coat, clean-shaven.
- Flat 2D cartoon look in every beat — no beat drifts photorealistic.
- No beard/moustache appears, no extra limbs or faces.
- No invented readable text, amounts, or logos on screens/boards.
- Scene images/clips dominate the frame; overlay text stays minimal.

A frame that breaks any of these is regenerated once; if it breaks
again, that beat uses a clean still image instead of a clip.
