# Versions

Pinned inputs for `tylercope/art-dcgan-torch7:cuda9`.

## Base image

| Item | Value |
|------|-------|
| Requested tag | `nvidia/cuda:9.0-cudnn7-devel-ubuntu16.04` |
| Status | Missing from Docker Hub (as of 2026-11) |
| Fallback | `ezyang/cuda:9.0-cudnn7-devel-ubuntu16.04-20180318` |
| Fallback digest | `sha256:1af9e0ade5c47b5cbbfa4846d226dda1428786ad2175e9cf163f9f148c273797` |
| Platform | `linux/amd64` |
| CUDA / cuDNN | 9.0 / 7 |
| Host glibc | 2.23 (Ubuntu 16.04) |

## Git pins

| Repo | Ref | Commit |
|------|-----|--------|
| `torch/distro` | pin | `0219027e6c4644a0ba5c5bf137c989a0a8c9e01b` |
| `soumith/cudnn.torch` | `R7` | `f53fc2b365421155c102066db60674fb9b802ec2` |
| `tylercope/art-DCGAN` | `repro/torch7-docker-2026` | `a8b797171d7fddc9b369116cce6b578ed2d1432b` |
| `robbiebarrat/art-DCGAN` (upstream) | `master` | `43b99ad480fb4a9e942fca58b6c8a6bfa48e1d12` |
| `fmassa/optimize-net` | pin | `d380df067126f14ea3e1a0d35f21c322e957e804` |

## Image

| Item | Value |
|------|-------|
| Hub repository | `tylercope/art-dcgan-torch7` |
| Lua | PUC-Rio Lua 5.1 (`TORCH_LUA_VERSION=LUA51`) |
| CUDA archs | `sm_61` (Pascal), `sm_70` (Volta / V100) |

`cuda9` moves with each rebuild. Dated tags do not.

| Tag | Digest | art-DCGAN commit | Notes |
|-----|--------|------------------|-------|
| `cuda9-20261129` | `sha256:fae23780d228cee5a2ef4b46becad3b8b9540ffbc43d4539585a41a069bb9edf` | `37087f0` | First build with the dataset exporter. The run in [`results/landscape-775`](results/landscape-775/) used an earlier build with the same Torch install and art-DCGAN commit |
| `cuda9-20261130` | `sha256:09232c10666db970673794e03056d904306349bd7bc1f1a6a68b085275c8a91f` | `a8b7971` | Current `cuda9` |

## Dataset export (baked into image)

| Item | Value |
|------|-------|
| Miniconda installer | `Miniconda3-py39_4.12.0-Linux-x86_64.sh` |
| Install prefix | `/opt/miniconda` |
| Conda env | `wikiart` (Python 3.9) |
| Wrapper | `/opt/bin/export-genre.sh` |
| Exporter | `/opt/bin/export_huggan_wikiart_genre.py` |
| Hugging Face | [`huggan/wikiart`](https://huggingface.co/datasets/huggan/wikiart) (~81 444 examples) |
| Dataset revision | `d559852d2b232e0fcf195e775866964f0564f2b5` (2023-03-22) |
| `landscape` class | 13 358 images |
| `landscape` corpus sha256 | `5fc7a93d4071f56951fa2a697bf7d42f17ff8658a5d6852cb47d1051fd6aeb55` (the files behind `results/landscape-775`) |
| `abstract_painting` class | 4 968 images |
| `abstract_painting` corpus sha256 | `6a569ef41906eb4c74dc7220f7ed0f376c19a9994881fc7b1e8791838ad8db46` (the files behind `results/abstract-shift`) |

### Pip pins (`scripts/requirements-data.txt`, `--only-binary=:all:`)

| Package | Version |
|---------|---------|
| `numpy` | `1.24.4` |
| `pandas` | `2.0.3` |
| `pyarrow` | `12.0.1` |
| `Pillow` | `10.0.1` |
| `fsspec` | `2023.6.0` |
| `huggingface_hub` | `0.16.4` |
| `datasets` | `2.14.7` |

Current Miniconda installers need glibc ≥ 2.28 and will not run on this base; keep the 4.12.0 pin.
