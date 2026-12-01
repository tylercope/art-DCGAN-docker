# Landscape run, November 2026

The networks in the [landscape-775 release](https://github.com/tylercope/art-DCGAN/releases/tag/landscape-775) come from this run. It trained for 776 epochs and saved every 25. `saveIter=25` does not divide 776 and `main.lua` has no final save, so the network after epoch 776 was never written. The last checkpoint, and everything published here, is epoch 775.

| | |
|---|---|
| Finished | 2026-12-01 15:07 UTC |
| Host | Vast.ai, 1 × Tesla V100-SXM2-16GB, 14 cores, 40 GB disk |
| Image | An earlier build of `tylercope/art-dcgan-torch7:cuda9`, pulled when the instance was created on 2026-11-29. It has the same Torch install as `cuda9-20261129` (the md5 over `/opt/torch/install` is `91f3ab6cbfda72e4281fe98e8ec0dcb2` in both) and the same art-DCGAN commit, but not the dataset exporter. Its digest was not recorded. |
| Code | [`tylercope/art-DCGAN`](https://github.com/tylercope/art-DCGAN) at `37087f0` for training and `a8b7971` for the sample grids; `main.lua` is the same in both |
| Data | `landscape` class of `huggan/wikiart`, 13,358 JPEGs, corpus sha256 `5fc7a93d4071f56951fa2a697bf7d42f17ff8658a5d6852cb47d1051fd6aeb55`. Exported on the instance on 2026-11-30 with `scripts/export_huggan_wikiart_genre.py` as of `1ac29ff`, which reads the head of the dataset (`d559852`, unchanged since 2023-03-22), in a Python environment set up by hand whose package versions were not recorded. |
| Seed | 3256 |
| Time | 172 s per epoch, 37.1 h for 776 epochs |
| Cost | ~$6.42 (44 h × $0.146/hr instance uptime) |
| Stalled updates | 0 of 162,184 |
| Checkpoint size | generator 590 MB, discriminator 35 MB |

## Training

```bash
DATA_ROOT=/workspace/data/landscape dataset=folder gpu=1 display=0 \
  ndf=40 ngf=160 batchSize=64 noise=normal nz=100 fineSize=128 \
  niter=776 saveIter=25 nThreads=4 name=landscape \
  th main.lua 2>&1 | tee /workspace/logs/landscape_train_776.log
```

## Sample grids

```bash
for e in $(seq 25 25 775); do
  gpu=1 display=0 batchSize=36 noisetype=normal nz=100 seed=1 \
    net=/workspace/checkpoints/landscape_${e}_net_G.t7 \
    name=/workspace/out/progress/landscape_$(printf %03d $e) \
    th generate.lua
done
```

`seed=1` fixes the noise, so every grid renders the same 36 latent points. The animation uses the top-left 16 of each grid:

```bash
python3 scripts/make_progress_gif.py --tiles 4 --out landscape_progress.gif \
  $(for e in $(seq 25 25 775); do printf '%s:grids/landscape_%03d.png ' $e $e; done)
```

## Files

| File | What |
|---|---|
| `landscape_progress.gif` | the top-left 16 samples of each grid, one frame per checkpoint, epochs 25 to 775 |
| `grid_775.png` | all 36 samples at epoch 775 |
| `progress.png` | the top row of six samples at epochs 25, 100, 200, 400, 600 and 775 |
| `log-summary.txt` | output of `scripts/log-summary.sh` on the log, one line per 25 epochs |
| `landscape_train_776.log.gz` | the training log |
| `hf_landscape_export.log` | output of the exporter when the landscape set was made |
| `first_attempt_stale_cache.log` | a first start that failed within seconds, because the loader still held the file list of an earlier 3,585-image scrape at the same path |
| `SHA256SUMS` | checksums of the four network files in the release |

## Checking a download

Run `sha256sum -c SHA256SUMS` (`shasum -a 256 -c SHA256SUMS` on macOS) in the folder that holds the downloaded files. With the generator and the fork at `a8b7971` or later, `display=0 batchSize=36 seed=1 net=landscape_775_net_G.t7 th generate.lua` reproduces `grid_775.png`.
