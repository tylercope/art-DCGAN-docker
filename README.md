# art-DCGAN-docker

Reproduce Robbie Barrat’s [art-DCGAN](https://github.com/robbiebarrat/art-DCGAN) (Torch7) in a CUDA 9 / cuDNN 7 Docker image, train on a rented Tesla V100 (Vast.ai), and generate sample grids.

This repo is the **Docker + ops recipe**. The Lua training code comes from the pinned fork [`tylercope/art-DCGAN`](https://github.com/tylercope/art-DCGAN) (Barrat upstream plus small runtime fixes). Pins live in [`VERSIONS.md`](VERSIONS.md).

WikiArt data is for **non-commercial research** only — see [huggan/wikiart](https://huggingface.co/datasets/huggan/wikiart) and WikiArt.org terms.

---

## What this reproduces

This is a re-training with Barrat’s published code, not a copy of his network. The Google Drive links to his trained networks no longer give a download, so there is no original network to check the result against. His published sample grids are what is left to compare with.

| | Barrat, August 2017 | This recipe |
|---|---|---|
| Code | art-DCGAN | the same at `43b99ad`, plus the fixes listed in the [fork](https://github.com/tylercope/art-DCGAN) |
| Stack | Torch7; hardware not recorded | Torch7 at a pinned commit, CUDA 9, cuDNN 7, PUC-Rio Lua 5.1 in place of LuaJIT, Tesla V100 |
| Data | his own scrape of WikiArt’s landscape genre, [about 14,000 paintings](https://www.artnome.com/news/2018/3/29/ai-art-just-got-awesome) by his account | the `landscape` class of [huggan/wikiart](https://huggingface.co/datasets/huggan/wikiart), 13,358 paintings |
| `ndf` / `ngf` | not recorded; the README’s example uses 50 / 150, `main.lua` defaults to 40 / 160 | 40 / 160 |
| Epochs | the published checkpoint was named [`landscapes_776`](https://github.com/robbiebarrat/art-DCGAN/issues/3) | 776 |
| Seed | random, never published | random, printed in the log |

Two runs of this recipe will not match each other image for image either: `main.lua` draws a new seed for every run, the loader threads race, and GPU training is not bit-reproducible. What can be compared is the kind of image the network makes after the same amount of training.

---

## Results

![The same 16 latent points rendered by the generator saved at each checkpoint, epochs 25 to 775](results/landscape-775/landscape_progress.gif)

Each frame shows the same 16 latent points (`seed=1`, not hand-picked) rendered by the generator saved at that epoch. This run trained for 776 epochs but saved every 25, so its last checkpoint is epoch 775. The recipe below saves every 97 so that epoch 776 is written.

- All 36 samples at epoch 775: [`grid_775.png`](results/landscape-775/grid_775.png)
- The progression as a still image: [`progress.png`](results/landscape-775/progress.png)
- Run record, training log and checksums: [`results/landscape-775`](results/landscape-775/)
- Trained generator and discriminator, GPU and CPU versions: [landscape-775 release](https://github.com/tylercope/art-DCGAN/releases/tag/landscape-775) on the fork

Barrat’s samples from 2017 are in [his README](https://github.com/robbiebarrat/art-DCGAN#landscape-gan).

To try the trained generator without a GPU, download the CPU version and run it in the image:

```bash
curl -LO https://github.com/tylercope/art-DCGAN/releases/download/landscape-775/landscape_775_net_G_cpu.t7
docker run --rm --platform linux/amd64 -v "$PWD:/w" tylercope/art-dcgan-torch7:cuda9 \
  bash -c 'gpu=0 display=0 batchSize=36 net=/w/landscape_775_net_G_cpu.t7 name=/w/landscapes th generate.lua'
```

That writes `landscapes.png` with 36 new samples. With `seed=1` added it reproduces `grid_775.png`.

### Abstract shift

![The same 16 latent points after 0 to 400 updates on abstract paintings](results/abstract-shift/abstract_shift.gif)

Barrat’s README resumes the landscape network on abstract art for half an epoch and shows the same samples before and after. Here the epoch-775 pair is resumed on the 4,968 `abstract_painting` images of huggan/wikiart, in one run saved every 20 updates. Half an epoch of that set is about 40 updates, and at 40 the change is slight. The flat, saturated look arrives after about 200, by which point the network has been shown about 12,800 paintings. Barrat later put the number he showed his own network at about 400. A control of 400 more updates on landscapes keeps its look.

The record, the control, a still strip and the numbers are in [`results/abstract-shift`](results/abstract-shift/). Generators at seven of the steps are in the [landscape-775-abstract release](https://github.com/tylercope/art-DCGAN/releases/tag/landscape-775-abstract) on the fork.

---

## What you need

- Docker (linux/amd64 image; Apple Silicon works with Rosetta amd64 emulation)
- A [Vast.ai](https://vast.ai) account + CLI (`pip install vastai`), with SSH key attached in the Vast console
- A Docker Hub login if you build/push your own tag (or pull the published image below)
- Optional: Python 3.9+ on your laptop only if you prefer to export the dataset locally (the image already ships the exporter)

Published image used in this guide:

```text
tylercope/art-dcgan-torch7:cuda9
```

`cuda9` moves when the image is rebuilt. For an exact match, use a dated tag or digest from [`VERSIONS.md`](VERSIONS.md).

Compatible GPUs for this CUDA 9 image: **Tesla V100** (preferred), also Pascal cards (1080 Ti, Titan Xp, P100, …). Not RTX 30-series+.

---

## 1. Build or pull the image

```bash
# pull
docker pull tylercope/art-dcgan-torch7:cuda9

# or build (Apple Silicon: ensure Rosetta for amd64 is on)
docker buildx build --platform linux/amd64 \
  -t art-dcgan-torch7:cuda9 \
  -t tylercope/art-dcgan-torch7:cuda9 \
  --load .
```

Optional smoke on CPU (no GPU):

```bash
docker run --rm --platform linux/amd64 tylercope/art-dcgan-torch7:cuda9 \
  th -e "require 'torch'; require 'nn'; print(torch.randn(2,2))"
```

---

## 2. Rent a Vast.ai GPU

Install/auth the CLI, then search for a verified V100:

```bash
pip install vastai
vastai set api-key <YOUR_KEY>          # or paste key in ~/.vast_api_key

vastai search offers \
  'gpu_name=Tesla_V100 num_gpus=1 rentable=true verified=true reliability>0.98' \
  -o 'dph'
```

Create an instance with **enough disk** for the HF genre export + checkpoints. **80 GB** leaves room for several runs; **40 GB** is enough for the landscape corpus (about 11 GB) and the eight checkpoint pairs of the run below (about 5 GB).

```bash
# replace OFFER_ID with a row from search
vastai create instance OFFER_ID \
  --image tylercope/art-dcgan-torch7:cuda9 \
  --disk 80 \
  --ssh --direct
```

Wait until status is `running`, then note SSH from `vastai show instances` (direct `root@IP -p PORT`, or the `sshN.vast.ai` proxy).

```bash
# example shape — use your instance’s IP/port
ssh -p PORT root@IP
nvidia-smi
```

On the instance, once:

```bash
mkdir -p /workspace/data /workspace/checkpoints /workspace/out /workspace/logs
rm -rf /opt/art-DCGAN/checkpoints
ln -sfn /workspace/checkpoints /opt/art-DCGAN/checkpoints
# keepempty.sh is already at /opt/art-DCGAN/keepempty.sh in the image
```

---

## 3. Export a genre corpus from Hugging Face WikiArt

Barrat’s loader expects:

```text
<DATA_ROOT>/
  images/
    *.jpg
```

### Preferred — already in the image

After `docker pull tylercope/art-dcgan-torch7:cuda9` (or a rebuild that includes the Miniconda layer), the instance has a pinned conda env and exporter. On the GPU host:

```bash
rm -rf /workspace/data/landscape
/opt/bin/export-genre.sh --genre landscape --output-dir /workspace/data/landscape
```

No Miniconda bootstrap, no `scp` of scripts, no `pip install` on the rental. Pins live in [`VERSIONS.md`](VERSIONS.md) / `scripts/requirements-data.txt`.

Landscape is **13,358** JPEGs, about 11 GB. Run it in `tmux` if you want to detach. The exporter reads the dataset revision pinned in [`VERSIONS.md`](VERSIONS.md) and ends by printing a hash of the files it wrote. The hashes of the sets behind the [results](#results) are in `VERSIONS.md` too. An export made with other library versions can differ in its JPEG bytes, and so in its hash, while showing the same pictures.

Other genres: `abstract_painting`, `cityscape`, `genre_painting`, `illustration`, `nude_painting`, `portrait`, `religious_painting`, `sketch_and_study`, `still_life`, `Unknown Genre`.

Only `images/` may sit under `DATA_ROOT`. Extra sibling folders are treated as extra classes and will break training if they contain non-JPEGs.

### Optional — export on your laptop

If you prefer to build `DATA_ROOT` locally and upload:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r scripts/requirements-data.txt
python3 scripts/export_huggan_wikiart_genre.py \
  --genre landscape \
  --output-dir work/data/landscape_hf
rsync -av --progress -e 'ssh -p PORT' \
  work/data/landscape_hf/images/ root@IP:/workspace/data/landscape/images/
```

### Why not Barrat’s scraper

Barrat’s README builds the corpus with `genre-scraper.py`. WikiArt’s genre listings now stop at about 3,600 works: a landscape scrape in November 2026 returned 3,585 images, while the site counts about 24,000 landscapes. Upstream issues [#18](https://github.com/robbiebarrat/art-DCGAN/issues/18) (2018) and [#27](https://github.com/robbiebarrat/art-DCGAN/issues/27) (2020) report the same ceiling. `scripts/scrape_wikiart_genre.py` is the scraper used for that test; it needs `beautifulsoup4` and `lxml` and is not part of the image. The Hugging Face dataset is an older research copy of WikiArt, and its landscape class is close to the size Barrat reported.

---

## 4. Train

### Smoke run

Before the long run, train one short epoch and generate from it. A wrong `DATA_ROOT`, a stale cache or a GPU the image cannot use shows up here in a few minutes instead of hours in.

```bash
ssh -p PORT root@IP
cd /opt/art-DCGAN

export PATH=/opt/torch/install/bin:$PATH
export LD_LIBRARY_PATH=/opt/torch/install/lib:$LD_LIBRARY_PATH

DATA_ROOT=/workspace/data/landscape dataset=folder gpu=1 display=0 \
  niter=1 ntrain=1280 saveIter=1 name=smoke \
  th main.lua

gpu=1 display=0 batchSize=36 \
  net=/workspace/checkpoints/smoke_1_net_G.t7 \
  name=/workspace/out/smoke \
  th generate.lua

rm /workspace/checkpoints/smoke_1_net_*.t7 /workspace/out/smoke.png
```

`ntrain=1280` cuts the epoch to 20 batches. The grid is noise; what matters is that both commands finish.

### Full run

SSH in and start training in `tmux`. Barrat-like width with the **main.lua defaults** `ndf=40` / `ngf=160` (discriminator : generator filter counts), landscape run through **epoch 776**:

```bash
ssh -p PORT root@IP
tmux new -s landscape
cd /opt/art-DCGAN

export PATH=/opt/torch/install/bin:$PATH
export LD_LIBRARY_PATH=/opt/torch/install/lib:$LD_LIBRARY_PATH

DATA_ROOT=/workspace/data/landscape dataset=folder gpu=1 display=0 \
  ndf=40 ngf=160 batchSize=64 noise=normal nz=100 fineSize=128 \
  niter=776 saveIter=97 nThreads=4 name=landscape \
  th main.lua 2>&1 | tee /workspace/logs/landscape_train_776.log
```

Detach with `Ctrl-b d`. Reattach: `tmux attach -t landscape`.

| Knob | Value | Notes |
|------|-------|--------|
| `ndf` / `ngf` | `40` / `160` | Barrat defaults in `main.lua` (~1:4). Upstream README often shows `50`/`150`; this recipe uses the Lua defaults. A pilot with `50`/`150` stalled (see below). |
| `niter` | `776` | The epoch in the name of Barrat’s published landscape checkpoint. |
| `saveIter` | `97` | 776 = 8 × 97, so checkpoints land on 97, 194, …, 776 → `landscape_<epoch>_net_{G,D}.t7`. `main.lua` saves only when the epoch divides by `saveIter` and not at the end of the run, so a value that does not divide `niter` leaves the last epochs unsaved. |
| `batchSize` | `64` | Barrat recommendation. |
| `noise` / `nz` | `normal` / `100` | |
| `fineSize` | `128` | 128×128 outputs. |

Checkpoints are large: about 590 MB for the generator and 35 MB for the discriminator at these widths. The eight pairs take about 5 GB, so nothing needs pruning. If you save more often, run `scripts/keepempty.sh` in a second pane. It keeps the newest `KEEP` pairs per run name (default 3) and never removes the epochs listed in `MILESTONES`:

```bash
while true; do KEEP=3 MILESTONES="100 200 400" bash /opt/art-DCGAN/keepempty.sh; sleep 300; done
```

Rough time on a V100 with ~13k landscape images: ~170 s/epoch (~0.8 s/batch × 208 batches) → on the order of **~36 hours** for `niter=776` (plus checkpoint I/O). Measured figures for one run are in [`results/landscape-775`](results/landscape-775/).

### Check the run is alive

A DCGAN can stall. The discriminator becomes certain about every image, the loss saturates and neither network learns. The log then shows `Err_G: 27.6310` and `Err_D: 0.0000` on every update. Torch’s `BCECriterion` adds 1e-12 inside the logarithm, so 27.63 = −ln(1e-12) is the largest value the loss can take.

A pilot run for this repo (3,585 scraped images, `ndf=50 ngf=150` as in the upstream README’s example) was in that state from before epoch 5 until somewhere between epochs 75 and 80 of 100, then recovered on its own. Three quarters of the run trained nothing.

Check after the first few epochs, and again whenever you look in:

```bash
/opt/bin/log-summary.sh /workspace/logs/landscape_train_776.log
```

It prints the seed, the number of stalled updates, the mean time per epoch and the mean losses every fifth epoch. A live run has no stalled updates; in the pilot’s healthy stretch the means were about `Err_D` 1.2 and `Err_G` 1.3. If the stalled count is climbing, stop the run and start it again. The seed is drawn at random, so a restart is a different run. If it stalls again, give the discriminator fewer filters relative to the generator, which is the upstream README’s advice for this failure.

### If the run is interrupted

Resume from the newest pair of checkpoints. Epoch numbering restarts at 1, so a continuation under the same name would overwrite the first run’s files: give it its own name and the number of epochs still to run. The optimizer state is not saved, so the continuation starts with a fresh one.

```bash
DATA_ROOT=/workspace/data/landscape dataset=folder gpu=1 display=0 \
  batchSize=64 noise=normal nz=100 fineSize=128 \
  netG=/workspace/checkpoints/landscape_388_net_G.t7 \
  netD=/workspace/checkpoints/landscape_388_net_D.t7 \
  niter=388 saveIter=97 nThreads=4 name=landscape_r2 \
  th main.lua 2>&1 | tee /workspace/logs/landscape_r2_train.log
```

`landscape_r2_97` is then epoch 485 of the whole run and `landscape_r2_388` is epoch 776. `ndf` and `ngf` have no effect when checkpoints are loaded.

### Shift to another genre

Barrat’s README resumes a landscape network on abstract art for a short time to get abstract landscapes. To repeat that, export the second genre under its own `DATA_ROOT`, so that the loader builds a new file list, and resume from a finished pair. `ntrain` sets how many images count as one epoch, so a quarter of the set with `saveIter=1` saves a pair every quarter pass:

```bash
/opt/bin/export-genre.sh --genre abstract_painting --output-dir /workspace/data/abstract
N=$(ls /workspace/data/abstract/images | wc -l)

DATA_ROOT=/workspace/data/abstract dataset=folder gpu=1 display=0 \
  batchSize=64 noise=normal nz=100 fineSize=128 \
  netG=/workspace/checkpoints/landscape_776_net_G.t7 \
  netD=/workspace/checkpoints/landscape_776_net_D.t7 \
  ntrain=$((N / 4)) niter=20 saveIter=1 nThreads=4 name=abstract_dose \
  th main.lua 2>&1 | tee /workspace/logs/abstract_dose.log
```

That writes 20 pairs, about 12.5 GB. Check the disk first: a full disk ends the run with a truncated file. Render each pair with the same `seed`, as in “Grids across training”, to watch the same samples change. The same command on the first genre’s `DATA_ROOT` is the control. One such run is in [`results/abstract-shift`](results/abstract-shift/).

### Loader threads

Each loader thread builds a whole batch by itself, and `nThreads=4` is the script’s default. Every log line reports the time for the update (`Time`) and the part of it spent waiting for data (`DataTime`). If the two are close, the run is waiting on JPEG decoding, not the GPU, and more threads should shorten it: set `nThreads` to the number of cores (`nproc`).

---

## 5. Generate a sample grid

After a checkpoint exists (e.g. epoch 776, or an intermediate):

```bash
cd /opt/art-DCGAN
export PATH=/opt/torch/install/bin:$PATH
export LD_LIBRARY_PATH=/opt/torch/install/lib:$LD_LIBRARY_PATH

gpu=1 display=0 batchSize=36 noisetype=normal nz=100 \
  net=/workspace/checkpoints/landscape_776_net_G.t7 \
  name=/workspace/out/landscape_776_gen \
  th generate.lua
# → /workspace/out/landscape_776_gen.png  (36 × 128×128 tiles)
```

Pull it down:

```bash
scp -P PORT root@IP:/workspace/out/landscape_776_gen.png .
```

### Grids across training

Every call to `generate.lua` draws new noise unless `seed` is set. With a fixed seed the same 36 latent points are rendered at every checkpoint:

```bash
for e in 97 194 291 388 485 582 679 776; do
  gpu=1 display=0 batchSize=36 noisetype=normal nz=100 seed=1 \
    net=/workspace/checkpoints/landscape_${e}_net_G.t7 \
    name=/workspace/out/landscape_${e}_gen \
    th generate.lua
done
```

Copy the grids down and stack the first row of each into one figure (needs Pillow; the venv from step 3 has it):

```bash
mkdir -p work/out
scp -P PORT 'root@IP:/workspace/out/landscape_*_gen.png' work/out/
python3 scripts/make_progress_figure.py --out work/out/progress.png \
  $(for e in 97 194 291 388 485 582 679 776; do echo $e:work/out/landscape_${e}_gen.png; done)
```

For an animation, `scripts/make_progress_gif.py` takes the same `LABEL:PATH` arguments and writes one labelled frame per grid:

```bash
python3 scripts/make_progress_gif.py --tiles 4 --out work/out/progress.gif \
  $(for e in 97 194 291 388 485 582 679 776; do echo $e:work/out/landscape_${e}_gen.png; done)
```

`--tiles 4` keeps the top-left 16 samples of each grid. With all 36 the file is about twice the size.

---

## 6. Stop spending

```bash
vastai stop instance INSTANCE_ID      # preserve disk; still may incur storage
vastai destroy instance INSTANCE_ID   # delete disk permanently
```

Copy `/workspace/checkpoints`, `/workspace/out` and `/workspace/logs` off the box with `rsync`/`scp` before destroy.

---

## Layout

| Path | Role |
|------|------|
| `Dockerfile` | Torch7 + CUDA 9 + pinned art-DCGAN + Miniconda `wikiart` env |
| `start.sh` | Keepalive / optional SSH for RunPod-style hosts |
| `VERSIONS.md` | Base image, git commits, Miniconda / pip pins |
| `scripts/export_huggan_wikiart_genre.py` | HF WikiArt → `DATA_ROOT/images` (also `/opt/bin/…` in image) |
| `scripts/export-genre.sh` | Activates conda env + runs exporter (`/opt/bin/export-genre.sh`) |
| `scripts/requirements-data.txt` | Pinned binary wheels for the exporter |
| `scripts/scrape_wikiart_genre.py` | WikiArt genre scraper, kept for reference; not in the image |
| `scripts/log-summary.sh` | Seed, stall count and loss means from a training log (`/opt/bin/log-summary.sh`) |
| `scripts/keepempty.sh` | Retain newest N checkpoint pairs (`/opt/art-DCGAN/keepempty.sh`) |
| `scripts/make_progress_figure.py` | Stack the first row of several sample grids into one figure (run locally) |
| `scripts/make_progress_gif.py` | Animate sample grids from successive checkpoints as a GIF (run locally) |
| `scripts/make_shift_figure.py` | Put sample grids side by side with arrows, before and after further training (run locally) |
| `scripts/measure_grids.py` | Change, saturation and fine detail of sample grids against a reference grid (run locally) |
| `/opt/art-DCGAN` in the image | Training / generate code (do not put under `/workspace`) |
| `/opt/miniconda` in the image | Miniconda + `wikiart` env for dataset export only |
| `/workspace` on the GPU host | Data, checkpoints, logs, outputs |

---

## Troubleshooting

- **`Not a JPEG file: starts with 0x47 0x49`** — a GIF (or other) landed under `DATA_ROOT`. Remove it; keep only `images/*.jpg` under `DATA_ROOT`.
- **Stale dataset cache** — if you replace images under the same `DATA_ROOT`, delete `/opt/art-DCGAN/cache/*` before training or the loader may keep the old file list / size.
- **Disk full mid-run** — raise `--disk` on create, lower checkpoint retention (`keepempty` / larger `saveIter`).
- **Offer gone** — re-run `vastai search offers …` and create with a new id; the rest of the recipe is unchanged.
- **CPU `gpu=0`** — supported in the pinned fork for smoke tests; full landscape training wants a V100-class GPU.
- **Older images** — `cuda9-20261129` lacks `/opt/bin/log-summary.sh` and the `seed` option of `generate.lua`, which is then ignored without an error. Copy `scripts/log-summary.sh` over with `scp`, and once training has finished update the code with `git -C /opt/art-DCGAN fetch origin && git -C /opt/art-DCGAN checkout a8b797171d7fddc9b369116cce6b578ed2d1432b`.
- **`/opt/bin/export-genre.sh: not found`** — the running Vast image predates the Miniconda bake-in. Rebuild + push `tylercope/art-dcgan-torch7:cuda9`, then create a new instance (or recreate) from that tag. Do not hand-bootstrap Miniconda on the rental unless you are stuck on an old image mid-export.

---

## License

The files in this repository are released under the MIT license (see [`LICENSE`](LICENSE)). The image also contains art-DCGAN under its own modified BSD license, which adds that outputs of Barrat’s pre-trained models may not be sold or used for profit. The WikiArt images are for non-commercial research only.
