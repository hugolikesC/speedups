# Rolling weights on a parcel packing line

A dashboard requests the lightest parcel, heaviest parcel and total weight scanned in the past ten minutes. Each production run packs 6 to 30 parcels around one of nine nominal weights from 180 to 12,000 grams. Integer weights vary by up to five percent. The last run can end early.

Scans arrive one to five seconds apart. Each run boundary has a one-in-32 chance of a pause lasting three to eighteen minutes, sometimes emptying the window. Regular polls advance both endpoints. Adjacent swaps roughly every 20 to 44 polls model delayed delivery. Frequent polls may repeat a window. The model assumes one line, complete scans and no weight corrections.
