# Frontend thumbnail media policy

The packaging candidate installs a fixed ImageMagick policy in the immutable
container image. It allows Omeka to read BMP, GIF, ICO, JP2, JPEG, PNG, TIFF,
and WebP images and to write JPEG thumbnails. TIFF remains a supported format,
including compression modes supported by the pinned `libtiff` runtime.

HEIC and AVIF are denied even though their decoder may be present as a
transitive ImageMagick runtime dependency. PDF and PostScript conversion stays
disabled, matching the preceding Bookworm image. Memory, mapped memory,
temporary disk, pixel area, dimensions, processing time, threads, and image
list length are bounded by `packaging/imagemagick-policy.xml`.

## Before rollout

An administrator must compare the site's customized Omeka allowed MIME types
and extensions with the approved list above. A site that already accepts an
additional image format must either remove it before rollout or complete the
enablement review below. The application defaults are not changed by this
candidate.

## Enabling another format later

Media support is not a runtime switch. Enabling HEIC, AVIF, or another decoder
requires all of the following in a new candidate:

1. Select and pin patched decoder libraries and their immutable source/package
   evidence.
2. Add the coder to `packaging/imagemagick-policy.xml` through review.
3. Have an Omeka administrator update the site's MIME-type and extension lists.
4. Add valid, malformed, oversized, and resource-exhaustion fixtures.
5. Rebuild twice, scan the exact image digest, generate SBOM and provenance,
   sign and verify the digest, and publish a new immutable digest.

Existing pods cannot activate a decoder through an environment variable,
ConfigMap, or writable policy mount.

## Runtime and debug images

The default `runtime` target contains Apache, PHP, required extensions,
runtime libraries, ImageMagick, and the application. Compilers, development
headers, and PHP build helpers are removed. `make debug-image` builds the
separate `debug` target for local diagnostics. It is labeled non-deployable,
runs as the same non-root user, and must never be used by a deployment manifest
or published as the candidate runtime.
