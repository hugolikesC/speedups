# Summing usable crate capacity over moving routes

Each manifest line specifies a move, model, quantity and lining. Legs match by move. Models and linings match independently by their respective codes. Every matching combination contributes quantity times kilometres times three usable dimensions. Each dimension equals the internal span minus twice the corresponding padding. Signed values and duplicate rows count exactly as supplied.

Sum distances by move first. When the number of physical model and lining pairs is at most one third of the manifest length, tabulate their volumes by code pair. This heuristic bounds setup work. Otherwise, if both catalogues have unique codes, look up each line directly.

With repeated codes, combine quantity times distance by code pair. For each catalogue key, accumulate eight sums of coordinate products, one per subset of axes. The empty product counts rows. Scale lining coordinates by negative two. Each expanded volume term pairs a model subset with its complementary lining subset. Taking products within each row preserves correlations.

Expected time and auxiliary space are linear in total input rows under ordinary dictionary costs. Sparse matches can waste preparation work.
