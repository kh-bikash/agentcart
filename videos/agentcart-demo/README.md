# AgentCart product demo

An 80-second cinematic walkthrough built from the deployed AgentCart product. It uses real interface captures, synchronized narration, cursor clicks, focus-lock camera moves, and motion-directed transitions to show the complete commerce flow without inventing product behavior.

## Preview and verify

```bash
npm run dev
npm run check -- --snapshots --samples 15 --caption-zone "x0=0;y0=.83;x1=1;y1=1;severity=error;seek=.2,.5,.8" --frame-check
```

The final render is intentionally generated only after visual approval:

```bash
npm run render -- --output renders/agentcart-demo.mp4 --fps 30 --quality high
```

The composition is pinned to HyperFrames `0.8.15` for reproducibility. Source screens are preserved at UI fidelity; polish comes from crops, camera movement, callouts, narration, and sound design rather than altered product claims.
