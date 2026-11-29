# Project overview in plain words (start here)

This page explains what the project does and what every round of experiments found, without
the jargon. The detailed write-ups are linked at the end of each section.

## The problem

Two cameras film the same moving person, but their videos are not synchronised. One camera
may have started recording a few frames later than the other. We want to recover that time
offset from the video alone.

## How synchronisation works here

1. **Find the same physical points in both videos.** For example someone's left wrist, right
   knee or head. The datasets give us the true positions of 16 body joints in every frame,
   which is why "joints" come up all the time. They are simply convenient points that both
   cameras see.
2. **Check whether the two views agree.** We know where the two cameras are relative to each
   other. If frame *i* of camera A and frame *j* of camera B were taken at the same moment, the
   wrist seen in A and the wrist seen in B must be consistent with one single 3D position. If
   the frames are from different moments, the wrist has moved in between and the two views
   disagree.
3. **Try every possible offset** (−15 to +15 frames) and pick the one where the views agree
   best.

## What the project compares

Step 2 is easy for normal cameras. For **fisheye** cameras, whose very wide lenses bend
straight lines, there are three ways to do the check:

| method | idea | weakness |
|---|---|---|
| **naive (pinhole)** | pretend the fisheye is a normal camera | wrong near the image edges, where the bending is strongest |
| **rectify** | un-bend the image into a normal 120° view, then check | throws away everything outside that view, again the edges |
| **ours (ray)** | turn each point into a viewing direction using the exact fisheye lens model, then check | none in principle |

The claim to test: our method should be best, especially for points near the edge of the
fisheye image.

## Data used (existing datasets only, nothing generated)

- **UnrealEgo2:** synthetic. Two fisheye cameras on a pair of glasses looking down at the
  wearer's own body. The body sits near the image edges.
- **UnrealEgo-RW:** the same glasses rig, but a real person in a real studio. We use 12
  sequences with video.
- **Harmony4D:** real. A ring of about 20 GoPro fisheye cameras around two people hugging,
  sword fighting or dancing. The people are mostly near the image centre.

## What we found, round by round

**Round 1: perfect points, full clips** ([README](README.md)). With the true joint positions
and the whole clip, all three methods find the offset almost every time. On easy data the
naive method is good enough.

**Round 2: where the naive method breaks** ([STRESS_TESTS.md](STRESS_TESTS.md)). Still with
perfect points, it fails:
- for points more than 45° from the image centre;
- for short clips (3–10 frames), where there are too few frames to average out its error;
- for cameras that face each other from far apart (Harmony4D).

Rectifying fails for points more than 70° from the centre, because it throws them away. Our
method holds up in all of these.

**Round 3: points from a tracker on real video** ([TRACKS_H4D.md](TRACKS_H4D.md)). Real
video doesn't come with true joint positions. A point tracker (CoTracker3), started on the
joints, drifts and jumps onto the other person, so all methods get the exact frame only about
half the time. Ours and rectify were usually within one frame. The naive method made the
biggest mistakes.

**Round 4: a body-joint detector instead of a tracker** ([DETECTIONS.md](DETECTIONS.md)).
A detector (RTMW) finds the joints fresh in every frame.
- On the Harmony4D GoPros: ours 77 %, rectify 74 %, naive 71 % exact. On short clips the gap
  is clearer: ours 34 % against naive 21 %.
- On the head-mounted glasses: the detector fails. It was trained on people seen from the
  front, not on your own body seen from above through a fisheye lens.

**Round 5: a joint model built for the head-mounted glasses** ([EGO_RW.md](EGO_RW.md)).
We downloaded 9 more real head-mounted sequences (12 in total) and looked separately at joints
far from the image centre, where the methods should differ.
- **With the real detector's confident joints** (mostly hands, which sit at the fisheye edge on
  this rig), on 10-frame clips, using only joints more than 60° off-axis:
  - **Exact offset:** ours 23 %, naive 13 %, rectify 9 %.
  - **Consistency:** ours beats both on **11 of the 12 sequences and never loses**. This is the
    clearest real-video evidence for the project's claim.
  - **With perfect points:** the same comparison gives ours 100 %, rectify 89 %, naive 22 %.
- **The dataset authors' own joint network doesn't work for synchronisation.** It looks at
  both cameras together and makes their joints agree no matter which frames it's given, even
  20 frames apart. Agreement between the views then says nothing about timing, and every
  method fails. A network that looks at one camera at a time is what's needed.

**Round 6: keep the detector's hand points** ([ROUND6.md](ROUND6.md)). Round 5 kept only about 16 body
joints from the detector, and on the glasses rig only about 4 of them per frame were confident. The same
detector also finds about 40 points on the hands and fingers, which were thrown away. Keeping them, with
nothing else changed (same method, same cut, same trials):
- **10-frame clips:** ours goes from 31 % to **65 %** exact; better on all 12 sequences.
- **10-frame clips, joints more than 60° off-axis:** ours 34 %, naive 19 %, rectify 18 % (all three
  get the hand points). Ours beats naive on 11 of 12 sequences and rectify on 11 of 12.
- **Weighting each point by the detector's own confidence did not help:** that confidence barely
  predicts the detector's real error.

## What it all means

- **The core idea holds.** Handling the fisheye lens exactly (ours) matters for points near
  the image edge and for short clips, and that shows up on real video with real detections,
  consistently across sequences.
- **On easy data the naive method is fine,** so the report should present the regimes where it
  breaks: off-axis points, short clips, cameras facing each other.
- **Rectifying is a decent middle ground** until points leave its field of view. Then it
  breaks too, and ours doesn't.
- **The practical bottleneck on real video is finding the joints, not the geometry.** Generic
  detectors work on room cameras (Harmony4D) but only partly on head-mounted ones. The
  egocentric network we found ties the two views together. A single-view egocentric fisheye
  detector is the missing piece.

## Where the numbers and code are

- [STRESS_TESTS.md](STRESS_TESTS.md) has the summary table of every regime.
- Each round's page lists the scripts it used. They are numbered in `scripts/` in the order
  they were written (00–24).
- Downloaded data and model weights live in `data/` (git-ignored): about 7 GB, all under
  `/data`, nothing under `/home`.
