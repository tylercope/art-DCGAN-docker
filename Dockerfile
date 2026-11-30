# syntax=docker/dockerfile:1
# art-DCGAN (Torch7) for CUDA 9.0 + cuDNN 7, linux/amd64.
# Official nvidia/cuda:9.0-cudnn7-devel-ubuntu16.04 is gone; use historical mirror.
ARG BASE=ezyang/cuda:9.0-cudnn7-devel-ubuntu16.04-20180318@sha256:1af9e0ade5c47b5cbbfa4846d226dda1428786ad2175e9cf163f9f148c273797
FROM ${BASE}

ENV DEBIAN_FRONTEND=noninteractive

# NVIDIA's xenial apt repo signing keys have rotated; drop the repo lists or apt-get update fails (NO_PUBKEY).
RUN rm -f /etc/apt/sources.list.d/cuda.list /etc/apt/sources.list.d/nvidia-ml.list \
    && find /etc/apt/sources.list.d -type f -name '*cuda*' -delete 2>/dev/null || true \
    && find /etc/apt/sources.list.d -type f -name '*nvidia*' -delete 2>/dev/null || true

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates git curl wget sudo unzip build-essential cmake gfortran \
      libreadline-dev libjpeg-dev libpng-dev libgraphicsmagick1-dev \
      libopenblas-dev \
      openssh-server \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Torch7 distro — pin commit for reproducibility (see VERSIONS.md)
ARG TORCH_COMMIT=0219027e6c4644a0ba5c5bf137c989a0a8c9e01b
RUN git clone --recursive https://github.com/torch/distro.git /opt/torch \
    && cd /opt/torch \
    && git checkout "${TORCH_COMMIT}" \
    && git submodule update --init --recursive

WORKDIR /opt/torch

# Prefer apt OpenBLAS under amd64 emulation (avoids Illegal instruction / slow OpenBLAS builds).
# Skip compiling OpenBLAS inside install-deps when libopenblas is already present.
RUN bash install-deps || true

# LuaJIT segfaults under Rosetta/QEMU amd64 emulation when luarocks runs.
# Use PUC-Rio Lua 5.1 instead (officially supported by torch/distro).
ENV TORCH_LUA_VERSION=LUA51

# Known fix for building cutorch against CUDA 9+
ENV TORCH_NVCC_FLAGS="-D__CUDA_NO_HALF_OPERATORS__"
# Limit GPU archs: Pascal (6.1, e.g. 1080 Ti) + Volta (7.0, V100).
# Default cutorch builds many archs; under Rosetta that is extremely slow / can hang NVCC.
ENV TORCH_CUDA_ARCH_LIST="6.1;7.0"
# Cap parallelism: parallel NVCC on 8 GB Docker RAM can stall/OOM under emulation.
ENV MAKEFLAGS="-j2"
RUN ./install.sh -b

# Persist torch-activate env into image ENV
ENV PATH=/opt/torch/install/bin:${PATH} \
    LD_LIBRARY_PATH=/opt/torch/install/lib:${LD_LIBRARY_PATH} \
    LUA_PATH='/opt/torch/install/share/lua/5.1/?.lua;/opt/torch/install/share/lua/5.1/?/init.lua;./?.lua' \
    LUA_CPATH='/opt/torch/install/lib/lua/5.1/?.so;/opt/torch/install/lib/?.so;./?.so'

# cuDNN 7 bindings (the distro ships R5 bindings)
ARG CUDNN_TORCH_COMMIT=f53fc2b365421155c102066db60674fb9b802ec2
RUN git clone -b R7 https://github.com/soumith/cudnn.torch.git /tmp/cudnn.torch \
    && cd /tmp/cudnn.torch \
    && git checkout "${CUDNN_TORCH_COMMIT}" \
    && luarocks make cudnn-scm-1.rockspec \
    && rm -rf /tmp/cudnn.torch

# Extra rocks required by art-DCGAN (optnet always; display when display=1).
# luarocks' optnet rockspec uses git:// which is often refused; install from HTTPS clone.
ARG OPTNET_COMMIT=d380df067126f14ea3e1a0d35f21c322e957e804
RUN git clone https://github.com/fmassa/optimize-net.git /tmp/optnet \
    && cd /tmp/optnet \
    && git checkout "${OPTNET_COMMIT}" \
    && luarocks make rocks/optnet-scm-1.rockspec \
    && rm -rf /tmp/optnet
RUN luarocks install display || ( \
      git clone https://github.com/szym/display.git /tmp/display \
      && cd /tmp/display && luarocks make || true \
      && rm -rf /tmp/display \
    )

# art-DCGAN — tylercope repro fork (CPU gpu=0 fix, WikiArt UA, generate seed)
ARG ART_DCGAN_REPO=https://github.com/tylercope/art-DCGAN.git
ARG ART_DCGAN_COMMIT=a8b797171d7fddc9b369116cce6b578ed2d1432b
RUN git clone "${ART_DCGAN_REPO}" /opt/art-DCGAN \
    && cd /opt/art-DCGAN \
    && git checkout "${ART_DCGAN_COMMIT}"

# ---------------------------------------------------------------------------
# Dataset export toolchain (modern Python) — baked for reproducible Vast boots.
# Ubuntu 16.04 / glibc 2.23 cannot run current Miniconda (≥2.28); pin an older
# installer. Torch7 train/generate still uses the Lua stack above; this env is
# only for huggan/wikiart → DATA_ROOT/images.
# ---------------------------------------------------------------------------
ARG MINICONDA_INSTALLER=Miniconda3-py39_4.12.0-Linux-x86_64.sh
ARG MINICONDA_URL=https://repo.anaconda.com/miniconda/${MINICONDA_INSTALLER}
RUN curl -fsSL "${MINICONDA_URL}" -o /tmp/miniconda.sh \
    && bash /tmp/miniconda.sh -b -p /opt/miniconda \
    && rm -f /tmp/miniconda.sh \
    && /opt/miniconda/bin/conda create -y -n wikiart python=3.9 \
    && /opt/miniconda/bin/conda clean -afy

COPY scripts/requirements-data.txt /tmp/requirements-data.txt
RUN /opt/miniconda/envs/wikiart/bin/python -m pip install -U pip wheel \
    && /opt/miniconda/envs/wikiart/bin/python -m pip install --only-binary=:all: \
         -r /tmp/requirements-data.txt \
    && rm -f /tmp/requirements-data.txt

COPY scripts/export_huggan_wikiart_genre.py /opt/bin/export_huggan_wikiart_genre.py
COPY scripts/export-genre.sh /opt/bin/export-genre.sh
COPY scripts/log-summary.sh /opt/bin/log-summary.sh
COPY scripts/keepempty.sh /opt/art-DCGAN/keepempty.sh
RUN chmod +x /opt/bin/export_huggan_wikiart_genre.py /opt/bin/export-genre.sh \
      /opt/bin/log-summary.sh /opt/art-DCGAN/keepempty.sh

ENV PATH=/opt/bin:/opt/miniconda/bin:${PATH}

WORKDIR /opt/art-DCGAN

COPY start.sh /start.sh
RUN chmod +x /start.sh
CMD ["/start.sh"]
