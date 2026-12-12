# Posting to Wolfram Community

Wolfram Community's own pages give no notebook style guide. These conventions come from recent Staff Picks (for example *Voyager 1 at One Light-Day* and *The Riemann Hypothesis has a computer-checked proof*) and from the edits moderators made to earlier posts.

- **Post title**: `Gilbreath's wall through 4 × 10^18: a Lean-checked certificate`. The page shows it as the heading, so the notebook has **no Title or Subtitle cell**. A Title cell duplicates the heading, and moderators shrink or delete it.
- **No byline cell.** The post already shows your name and profile. Your contact details go at the end of the notebook.
- **Opening**: an italic abstract of one or two sentences between two thin rules. Section cells follow it.
- **Featured image**: upload `../figures/triangle.png` at the top of the post, above the embedded notebook. It becomes the thumbnail in topic lists.
- **Attach the .nb** so readers can download it, in addition to the embed.
- **Category**: Ideas. **Areas**: ruliology, mathematics-and-foundations, graphics-and-visualization.
- Before you post, evaluate the whole notebook once (Evaluation > Evaluate Notebook), so the embed shows outputs and pictures.

`md_to_nb.py` applies the cell rules automatically. Reuse it for later notebooks.
