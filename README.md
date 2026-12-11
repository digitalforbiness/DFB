# DFB

Site [dfb.digital](https://dfb.digital) : application React (Vite) dans `app/`, publiée sur GitHub Pages à chaque push sur `main` (`.github/workflows/deploy.yml`).

## Nouvelles pages (portfolio, Power Platform, création de sites, blog)

Ces pages viennent d'une mise à jour livrée en HTML. Leur contenu est importé dans l'application, où il s'affiche avec le menu et le pied de page du site :

```bash
python3 scripts/import_new_pages.py "<dossier site_dfb de la mise à jour>"
cd app && npm run build
```

Le script écrit `app/src/content/new-pages/` (contenu, styles limités à ces pages, titres et données SEO) et copie les images manquantes dans `app/public/images` sans jamais remplacer une image existante. Les routes sont créées automatiquement (`/portfolio`, `/portfolio-<projet>`, `/power-platform`, `/creation-sites-ecommerce-institutionnels`, `/blog/intelligence-artificielle-entreprise`). Les anciennes adresses en `.html` redirigent vers ces routes.

Les formulaires de ces pages utilisent `app/src/lib/dfbForms.js` (Web3Forms vers contact@dfb.digital, hCaptcha et anti-spam), comme le reste du site.
