# For tools/linux/run.sh: a QEMU that has AVX2 right, and what links a program for x86-64 with glibc.
FROM debian:trixie-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends qemu-user gcc-x86-64-linux-gnu libc6-dev-amd64-cross binutils-x86-64-linux-gnu python3 git file > /dev/null && rm -rf /var/lib/apt/lists/*
