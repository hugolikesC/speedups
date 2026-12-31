# Sizing a lamp catalogue for offline previews

A retailer exports a separate package for each compatible fixture, shade, finish and scene. The sum gives the bytes needed to store all packages for an offline showroom.

A fixture row gives its fitting code, finish family, mesh bytes and fixed texture bytes. A shade lists its fitting code, diameter in millimetres, mesh bytes and fabric texture bytes. Fittings must match. A finish supplies a matching family and three map sizes in bytes for colour, surface normals and roughness.

A scene specifies the largest shade diameter it can frame, the number of views and each image’s width and height in pixels. Exact fits qualify. Each view adds four bytes per pixel for uncompressed RGBA.

The estimate counts shared assets again in every package. It excludes headers, filesystem overhead and preinstalled backgrounds. Fitting codes simplify physical compatibility.
