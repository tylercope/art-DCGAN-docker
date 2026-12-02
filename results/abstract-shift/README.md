# Abstract shift, December 2026

Barrat’s README resumes his landscape network on abstract art for half an epoch and shows the same samples before and after. He published no network from it. This folder repeats the experiment from the epoch-775 pair of [`results/landscape-775`](../landscape-775/), in one continuous run that saved a pair every 20 updates, up to 400.

![The same 16 latent points after 0 to 400 updates on abstract paintings](abstract_shift.gif)

## What it shows

![Six latent points at epoch 775, after 20 to 400 updates on abstract paintings, and after 400 updates on landscapes](abstract_shift_strip.png)

- **At half an epoch the change is slight.** Half an epoch of this abstract set is about 40 updates. The compositions hold and fine detail drops.
- **The flat, saturated look comes later.** Saturation falls until about 120 updates, then climbs, passes its starting value at about 200 and ends about a third above it. By then the pictures are dark silhouettes and flat colour on the original compositions.
- **The control keeps its look.** 400 more updates on landscapes move the pixels too, but the pictures stay the same kind of landscape.

`measurements.txt` has the numbers for every step.

Barrat’s README gives the length of his abstract phase as half an epoch. In an interview of April 2018 he put the number of abstract paintings he showed the network at about 400, against 14,000 landscapes ([Bailey, “AI Art Just Got Awesome”](https://www.artnome.com/news/2018/3/29/ai-art-just-got-awesome)). Here 20 updates already show 1,280 paintings and change little, and the look arrives after about 12,800. So the effect took far more here than he describes. In November 2018 he advised a few epochs on the second set ([issue #16](https://github.com/robbiebarrat/art-DCGAN/issues/16)), which is closer to what it took.

His starting network and his paintings were different ones, and the continuous run and its control were each made once. This is his procedure applied to another network. It is not a copy of his figure.

## Runs

| | Abstract | Control |
|---|---|---|
| Started from | `landscape_775_net_G.t7` and `landscape_775_net_D.t7` | the same pair |
| Trained on | 4,968 abstract paintings | the 13,358 landscapes |
| Updates | 400 at batch size 64, a pair saved every 20 | 400, one pair saved at the end |
| Seed | 5260 | 7155 |
| Stalled updates | 0 | 0 |
| Time | 344 s | 322 s |

Both ran on 2026-12-01 on the instance of the landscape run, with art-DCGAN at `a8b7971`.

The abstract paintings are the `abstract_painting` class of `huggan/wikiart`: 4,968 JPEGs, corpus sha256 `6a569ef41906eb4c74dc7220f7ed0f376c19a9994881fc7b1e8791838ad8db46`. They were exported on the instance that day with `scripts/export_huggan_wikiart_genre.py` as of `1ac29ff`, in a Python environment rebuilt from `scripts/requirements-data.txt`.

A first attempt at the abstract run ended at its eighth save, when the disk filled. It was discarded and the run was repeated from the epoch-775 pair. The repeat is what this folder holds.

## Commands

```bash
N=$(ls /workspace/data/abstract/images | wc -l)        # 4968

DATA_ROOT=/workspace/data/abstract dataset=folder gpu=1 display=0 batchSize=64 noise=normal nz=100 fineSize=128 \
  netG=/workspace/checkpoints/landscape_775_net_G.t7 netD=/workspace/checkpoints/landscape_775_net_D.t7 \
  ntrain=$((N / 4)) niter=20 saveIter=1 nThreads=4 name=abstract_dose \
  th main.lua 2>&1 | tee /workspace/logs/abstract_dose.log

DATA_ROOT=/workspace/data/landscape dataset=folder gpu=1 display=0 batchSize=64 noise=normal nz=100 fineSize=128 \
  netG=/workspace/checkpoints/landscape_775_net_G.t7 netD=/workspace/checkpoints/landscape_775_net_D.t7 \
  ntrain=$((N / 4)) niter=20 saveIter=20 nThreads=4 name=control_dose \
  th main.lua 2>&1 | tee /workspace/logs/control_dose.log

for k in $(seq 1 20); do
  gpu=1 display=0 batchSize=36 noisetype=normal nz=100 seed=1 \
    net=/workspace/checkpoints/abstract_dose_${k}_net_G.t7 \
    name=/workspace/out/abstract_dose_$(printf %02d $k) th generate.lua
done
```

`ntrain` makes the script’s epoch a quarter of the abstract set, which is 20 updates, so save `k` is the network after `k` × 20 updates. `seed=1` is the seed of the landscape grids, so every grid here shows the same 36 latent points as `grid_775.png`.

## Separate short runs

Before the continuous run, three separate continuations of 20, 39 and 78 updates (seeds 3390, 1029 and 2908) and a control of 39 updates on landscapes (seed 8771) were made from the same pair. Their grids and logs are in `separate-runs/`. The last lines of `measurements.txt` show that they moved about as far as the continuous run at the matching steps.

## Files

| File | What |
|---|---|
| `abstract_shift.gif` | the top-left 16 samples at 0, 20, 40, … 400 updates |
| `abstract_shift_strip.png` | the top row of six samples at epoch 775, after 20, 40, 80, 160, 240, 320 and 400 updates on abstract paintings, and after 400 on landscapes |
| `abstract_shift_panels.png` | the top-left 16 samples at epoch 775, after 40 updates and after 400 |
| `grids/abstract_dose_01.png` to `grids/abstract_dose_20.png` | all 36 samples after each save |
| `grids/control_dose_20.png` | all 36 samples from the control |
| `measurements.txt` | output of `scripts/measure_grids.py`: change from `grid_775.png`, saturation and fine detail for every grid |
| `logs/` | the two training logs |
| `separate-runs/` | grids and logs of the separate short runs |
| `SHA256SUMS` | checksums of the seven generators in the [landscape-775-abstract release](https://github.com/tylercope/art-DCGAN/releases/tag/landscape-775-abstract) |

The released generators are saves 1, 2, 4, 8, 12, 16 and 20, converted with `utils/gpu2cpu.lua`. With one of them, `gpu=0` and `seed=1`, `generate.lua` reproduces the grid of that save.
