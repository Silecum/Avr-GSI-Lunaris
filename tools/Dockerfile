FROM ubuntu:26.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    aapt apksigner zipalign secilc android-sdk-libsparse-utils erofs-utils \
    python3 openssl curl ca-certificates unzip zip xz-utils \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/tools \
    && curl -fsSL -o /opt/tools/baksmali.jar https://github.com/baksmali/smali/releases/download/3.0.10/baksmali-3.0.10-fat.jar \
    && curl -fsSL -o /opt/tools/smali.jar https://github.com/baksmali/smali/releases/download/3.0.10/smali-3.0.10-fat.jar \
    && curl -fsSL "https://android.googlesource.com/platform/external/avb/+/refs/heads/main/avbtool.py?format=TEXT" \
       | base64 -d > /opt/tools/avbtool.py \
    && chmod +x /opt/tools/avbtool.py \
    && ln -s /opt/tools/avbtool.py /usr/local/bin/avbtool
WORKDIR /work
RUN python3 -c 'import re,urllib.request,xml.etree.ElementTree as ET; d=urllib.request.urlopen("https://dl.google.com/dl/android/maven2/com/android/tools/build/group-index.xml").read(); vs=ET.fromstring(d).find("aapt2").attrib["versions"].split(","); st=[v for v in vs if not any(t in v for t in ("alpha","beta","rc"))]; v=sorted(st or vs,key=lambda s:[int(x) for x in re.findall("[0-9]+",s)])[-1]; print("Downloading aapt2:",v); urllib.request.urlretrieve(f"https://dl.google.com/dl/android/maven2/com/android/tools/build/aapt2/{v}/aapt2-{v}-linux.jar","/tmp/aapt2.jar")' \
    && mkdir -p /opt/aapt2 \
    && unzip -q /tmp/aapt2.jar -d /opt/aapt2 \
    && chmod +x /opt/aapt2/aapt2 \
    && rm -f /tmp/aapt2.jar
ENV PATH="/opt/aapt2:${PATH}"
