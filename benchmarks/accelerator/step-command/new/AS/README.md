# Staggered transfers at a fastener packing line

Two presses feed separate bins. The faster press produces roughly twice as many parts per stroke. A shared packing bin receives a full batch from just one feed bin at a time. The four counts track loose parts at the fast press, loose parts at the slow press, parts waiting for packing and parts already packed.

Each tick packs the waiting batch and transfers the selected bin's contents. Both presses then deliver new lots. The gate sequence repeats fast, slow, fast. Consecutive fast transfers across a cycle boundary are intentional. Each interval allows two to five press strokes.

Every existing part goes to exactly one destination. The routing coefficients therefore stay zero or one under composition. New lots add at most 170 parts per tick, bounding growth linearly. The model assumes adequate bin space and enough time to pack each batch.

Run `python3 -IBS -bb check.py`.
