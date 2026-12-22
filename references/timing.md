# Timing and implementation

Use these authored recipes at 30 fps. For another frame rate multiply frame numbers by fps / 30 and round. Positions use canvas fractions unless stated otherwise. The examples translate sampled movements into workable designs. Original effects, project layers, curves and sound stems are unavailable.

## Set the rhythm

Map the described landmark in the [motion index](motion-index.md) to an impact in the new scene. Subtract the inspection start from the landmark for a first estimate of the lead. For study 01 the sampled lead is about 0.75 s, or 22–23 frames at 30 fps. The observation window captures only part of the animation. Adjust to the new read time.

- For travelling layers, let progress be `p = clamp((frame-start)/(end-start),0,1)`. Use `1-(1-p)^4` to brake on a target and `p*p*(3-2*p)` for a controlled departure and arrival. Keep camera velocity continuous through related shots.
- For a crisp scale accent, try 0.90 at frame 0, 1.025 at 7 and 1.00 at 12. Reserve overshoot for a reacting object. Hold the camera still while the viewer reads.
- Place a whoosh just before a move, a short impact where motion stops and a quiet reading interval afterwards. Before shifting a cut to a nearby sound, check the original music and speech. A sharp level rise can be a consonant. Avoid rapid high-contrast flashing.
- Start with 8% horizontal clearance. For portrait social placements keep vital text clear of top and lower controls, especially the bottom fifth. Adjust after checking the target crop. Let backgrounds bleed. Hold a short ending for at least 24 frames.

## Shape masks · 01, 13, 18, 24, 25, 31, 42, 44, 57

Measure the actual letter or object centre. For a circle at (x,y) in pixels, full cover needs radius `hypot(max(x,W-x),max(y,H-y))`. Start with a sharp word, fill its counter over frames 5–10 and expand the matte over 11–23. Put the next scene under the matte, the first scene below it and the shared dot on top. For 13 stretch a strip horizontally first. For 44 rotate two triangle vertices about the third and switch copy at minimum exposed area. Reverse the same operation for 24.

## Match cuts · 03, 08, 23, 27, 28, 53, 63, 67

Measure the visible mark in each new shot. Scale each by target height divided by measured height, then translate the optical centre to the same screen point. Correct for perspective on real surfaces. Try a sequence of 6, 5, 5, 8 and 24 frames. Cut the background without moving the foreground. In 63 protect the outside margins throughout. If the mark jumps at the cut, correct the registration before adding any blur.

## Guided demos · 04, 11, 16, 17, 39, 49, 65, 66

Track four bezel corners for a filmed screen. Put corner-pinned content inside the screen matte and instructions in viewport space. Use 0–9 to establish the target, 10–25 for one scroll and 26–44 to hold the selection. Release the caption once the result is visible. For 39 use foreground coverage instead of a synthetic wipe.

## Data stories · 05, 21, 41

Keep the unit and baseline fixed. Reveal the value over 12 frames, then offset bars by two frames each with an 11-frame rise. End each bar at the supplied value on a common scale. For 41 keep the number readable until the dots have settled, then vary their radius by the square root of local luminance to form an image. Use real source data or label the chart as illustrative.

## Camera moves · 06, 30, 32, 40, 62

For a panel at depth z use `screenX = cx + f*x/z` and `scale = f/z`. Separate near and far panels, advance the camera for 20 frames and brake over 10. Cull surfaces before z reaches zero. For 30 align camera direction and horizon on both takes. Cut at maximum occlusion. For 32 reuse one plane and animate the camera crop from detail to detail. Avoid stacking independent zooms on the UI.

## Galleries · 07, 20, 22, 43, 45, 52, 58, 61, 70

At the action point (cx,cy), place item k at `(cx + r*cos(a), cy + r*sin(a))` with `a = 2*pi*k/N + rotation`. Use eight to ten tiles. Start each one frame apart and take 12 frames to reach about 35% of the short edge. Reduce rotation from about 60 degrees to zero. Reserve the middle for the result. For 52 use a rising diagonal. For 70 use equal distances around a rounded rectangle. For 45 use a ballistic arc with a foreground lip hiding the landing.

## Interface focus · 02, 09, 10, 14, 19, 33, 34, 51, 55, 60, 68

Establish the target for 8 frames. Press to 94% size over 3 frames, expand the parent bounds over 12 frames and stagger rows by 3. Keep type sharp by laying out at final size inside an animated clip. For 14 follow the caret with a slight delay and stop before submission. For 68 translate existing rows by a fixed pitch while the new row grows from below.

## Kinetic type · 12, 15, 26, 36, 46, 64

For 12 or 46, replace the line on a common baseline and give the longest word the longest hold. At 30 fps try 10, 12 and 20 frames. For 15, precompute final advances, spread glyphs across an arch and rotate to the local tangent. Offset starts by one or two frames, interpolate to the final baseline over 14 frames and hold at least 15. For 64 use a grid as the intermediate pose. Keep connected text shaped as a run.

## Drawn paths · 29, 37, 38, 47, 48, 50, 59, 69

Trim a path by arc length over 15 frames. Attach the moving tip to its sampled position, using the tangent for the arrowhead. Follow with a six-frame fill, then remove guides. For 29 transfer one prop axis to the next. For 47 keep the same coordinates from construction to finished symbol. For 59 carry the central light into the edge of the next panel and drop the glow before small text appears.

## Worked cut · project showcase

| Frames at 30 fps | Study | Direction |
| --- | --- | --- |
| 0–44 | 01 | Form a dot inside the opening word, expand its mask and keep the dot visible. |
| 45–119 | 07 | Move the dot onto a real action. On the tap fan out six project cards. |
| 120–224 | 32 | Push into the selected card and hold on a readable working feature. |
| 225–269 | 15 | Assemble a short benefit from an arch. |
| 270–299 | 47 | Land on the product mark with the motion already settled. |
