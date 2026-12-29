FROM python:3.12-slim AS peach_fetch
RUN python -I -c "import hashlib, io, urllib.request, zipfile; \
url = 'https://sourceforge.net/projects/peachfuzz/files/Peach/3.1/peach-3.1.124-linux-x86_64-release.zip/download'; \
data = urllib.request.urlopen(url, timeout=600).read(); \
assert hashlib.sha1(data).hexdigest() == 'b0e8420226ecd14f67a7d0f1dba85b8684a54387', 'Peach SHA-1 mismatch'; \
zipfile.ZipFile(io.BytesIO(data)).extractall('/peach')"

FROM mono:5.4@sha256:2fe187d8fe3bf4e0f922b8a0e493b8bc538ff50e8c5548a6d991bd0be90ee666 AS peach_runtime
COPY --from=peach_fetch /peach /peach

FROM python:3.14-slim-trixie@sha256:0514bc76712d64f8bb48adcb95b1ab0d88c69fee95d62fe4c18ee948bee9b1e1

# The Debian packages come from one snapshot of the archive, so that a later build installs
# the same versions of the parsers' and implementations' libraries.
ARG DEBIAN_SNAPSHOT=20261023T000000Z
ENV DEBIAN_FRONTEND=noninteractive
RUN printf '%s\n' "Types: deb" \
      "URIs: http://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}" \
      "Suites: trixie trixie-updates" "Components: main" \
      "Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg" "" "Types: deb" \
      "URIs: http://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}" \
      "Suites: trixie-security" "Components: main" \
      "Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg" \
      > /etc/apt/sources.list.d/debian.sources \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends \
      build-essential clang-19 llvm-19 libclang-rt-19-dev cmake autoconf automake libtool \
      pkg-config git curl ca-certificates xz-utils perl \
      zlib1g-dev \
      libgd-dev libgdk-pixbuf-2.0-dev libjson-c-dev libsimdjson-dev \
      imagemagick netpbm ffmpeg tar p7zip-full unar openjdk-21-jdk-headless \
 && rm -rf /var/lib/apt/lists/*
ENV LLVM=/usr/lib/llvm-19/bin

# Toolchains of the Go, Rust and JavaScript implementations, at the versions they
# were written against (newer than Debian's).
ARG GO_VERSION=1.27.1
ARG RUST_VERSION=1.99.1
ARG NODE_VERSION=26.10.0
RUN arch="$(dpkg --print-architecture)" \
 && curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-${arch}.tar.gz" | tar -C /usr/local -xz \
 && node_arch="$([ "$arch" = amd64 ] && echo x64 || echo arm64)" \
 && mkdir -p /opt/node \
 && curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-${node_arch}.tar.xz" \
      | tar -C /opt/node --strip-components 1 -xJ \
 && curl -fsSL https://sh.rustup.rs | env RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/rust \
      sh -s -- -y --profile minimal --default-toolchain "${RUST_VERSION}" --no-modify-path
ENV RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/rust \
    PATH=/usr/local/go/bin:/opt/rust/bin:/opt/node/bin:$PATH

WORKDIR /tablao/evaluation
# Each component is built from the files it needs, so that a change elsewhere rebuilds only
# what depends on it (./setup.sh and ./build.sh do the same steps in one go). The native
# components come first and the engine last, since the engine changes most often.
COPY evaluation/csubjects csubjects
COPY evaluation/scripts/build_parsers.sh evaluation/scripts/llvm_toolchain.sh scripts/
RUN scripts/build_parsers.sh
COPY evaluation/harness/differential/build.sh evaluation/harness/differential/fetch.py harness/differential/
COPY evaluation/harness/differential/drivers harness/differential/drivers
COPY evaluation/data/differential/MANIFEST.json data/differential/MANIFEST.json
RUN python3 -I harness/differential/fetch.py && harness/differential/build.sh
COPY evaluation/setup.sh evaluation/requirements.txt evaluation/requirements-lock.txt ./
COPY evaluation/harness/differential/requirements.txt harness/differential/requirements.txt
COPY fandango /tablao/fandango
RUN ./setup.sh
# Render the paper's TikZ illustrations and evaluation tables as standalone PDFs.
RUN apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends \
      texlive-latex-extra texlive-science texlive-pictures texlive-fonts-recommended poppler-utils \
 && rm -rf /var/lib/apt/lists/*
COPY evaluation .
COPY BUGS.md /tablao/

# Peach runs in this image too, without a nested Docker daemon.
COPY --from=peach_runtime /usr/bin/mono /usr/bin/mono
COPY --from=peach_runtime /usr/bin/mono-sgen /usr/bin/mono-sgen
COPY --from=peach_runtime /usr/lib/mono /usr/lib/mono
COPY --from=peach_runtime /usr/lib/libmono-btls-shared.so /usr/lib/libmono-btls-shared.so
COPY --from=peach_runtime /etc/mono /etc/mono
COPY --from=peach_runtime /peach /opt/peach
RUN apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends libgdiplus \
 && rm -rf /var/lib/apt/lists/*

ENTRYPOINT ["./evaluate.sh"]
CMD ["check"]
