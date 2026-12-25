MedVision Smart — Overleaf LaTeX Package
========================================

1. Upload `MedVision_Overleaf_Article.zip` to Overleaf:
   New Project -> Upload Project -> select the ZIP file.
2. In Overleaf Menu:
   - Compiler: pdfLaTeX
   - Main document: paper.tex
   - TeX Live version: 2023 or 2024 (standard `elsarticle` + `elsarticle-num` + `booktabs` + `hyperref`).
3. Files included:
   - paper.tex              : Main Elsevier-style two-column manuscript
   - tables_results.tex     : Modular result tables (Step 1, Controlled CPU, Platform latency)
   - appendix_configs.tex   : Appendix A (selected hyperparameters and configurations)
   - appendix_perseed.tex   : Appendix B (per-class breakdown and 23 controlled CPU runs)
   - references.bib         : Verified BibTeX bibliography
   - figs/                  : Vector PDF figures (fig_dice_ci, fig_training_curves, fig_size,
                              fig_gallery_six, fig_agreement, fig_controlled)
