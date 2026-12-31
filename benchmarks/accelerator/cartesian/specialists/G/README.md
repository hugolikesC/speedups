# Summing uncompressed recording sizes

This specialist assumes the fixed AM expression and leaves its expression argument unchecked. The four tables in order are takes (action, lead, tail, cameras), camera profiles (width, height, fps, pixel bytes), sound setups (rate, channels, sample bytes, sound header) and archive policies (frame header, clip header, manifest, copies).

Duration is action plus lead plus tail. Each copy includes a manifest, one sound file and one clip per camera. Sound bytes equal the header plus duration times rate times channels times sample bytes. Each clip adds its header to the frame count (duration times fps) multiplied by the frame size (frame header plus width times height times pixel bytes).

The sum separates across independent tables. Within a take, duration must multiply camera count before summation. Likewise each camera profile contributes its own pixel byte rate. Archive headers and manifests are weighted by copies before addition, so signed copy counts can cancel while header contributions remain.

Each absent table factor contributes its row count, including trailing unused tables. The calculation uses exact integers, constant auxiliary space and at most one pass per table.
