# Flutter and Android tools for the app, so that nothing has to be installed on the PC.
# The code is not copied: compose.yaml mounts it. How to use it: README.md.
FROM ghcr.io/cirruslabs/flutter:3.41.7

# Android parts that the app needs and the image does not bring. Without this step, every
# build would download them again.
RUN yes | sdkmanager \
    "platforms;android-34" \
    "platforms;android-35" \
    "ndk;28.2.13676358" \
    "cmake;3.22.1"

WORKDIR /repo/mobile
CMD ["bash"]
