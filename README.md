# DFB — dfb.digital

Site vitrine de Digital For Business, en HTML statique, publié sur GitHub Pages
(domaine `dfb.digital`, fichier `site_dfb/CNAME`).

## Structure

| Dossier | Contenu |
| --- | --- |
| `site_dfb/` | Le site publié tel quel (pages HTML, images, `sitemap.xml`, `robots.txt`, `404.html`). |
| `site_dfb/assets/dfb.js` | Formulaires (Web3Forms + hCaptcha → contact@dfb.digital) et bandeau cookies. |
| `site_dfb/assets/dfb.css` | Styles de ces intégrations (captcha, confirmations, bandeau cookies, défilement des références). |
| `scripts/integrations.py` | Injecte Google Tag Manager (GTM-MXRXD374), `dfb.css` et `dfb.js` dans chaque page. |
| `scripts/check_seo.py` | Vérifie titres, balises meta/OG, données structurées, sitemap et liens internes. |
| `scripts/build_portfolio.py` | Régénère le portfolio à partir de `scripts/portfolio-projects.json` (nécessite Pillow). |

## Mise en ligne

Chaque push sur `main` déclenche `.github/workflows/deploy.yml` qui vérifie le site
puis le publie. Une pull request lance seulement les vérifications.

Avant de pousser :

```bash
python3 scripts/integrations.py      # (re)pose GTM, formulaires et cookies sur toutes les pages
python3 scripts/check_seo.py         # doit afficher « 0 errors »
```

Après `scripts/build_portfolio.py`, relancez toujours `scripts/integrations.py` :
les pages portfolio régénérées perdent sinon le noscript GTM et `dfb.js`.

## Formulaires

Un formulaire est pris en charge par `dfb.js` dès qu'il porte l'attribut `data-dfb-form` :

```html
<form data-dfb-form="contact" data-subject="Contact site DFB — {Nom complet}" data-theme="light">
  <input name="Nom complet" required> …
  <button type="submit">Envoyer</button>
</form>
```

- l'attribut `name` de chaque champ sert de libellé dans l'e-mail reçu ;
- `{Champ}` dans `data-subject` est remplacé par la valeur saisie ;
- `data-captcha="false"` désactive hCaptcha (utilisé pour les inscriptions newsletter) ;
- un champ piège anti-robot est ajouté automatiquement.

Formulaires en place : accueil, contact, devenir partenaire, Power Platform,
sites web (avec captcha) ; newsletter de l'article et alertes emploi (sans captcha).

Les clés Web3Forms et hCaptcha sont publiques et se trouvent en tête de `dfb.js`.

## Revenir à l'ancienne version React

La dernière version React est conservée dans l'historique Git sous le tag
`react-final-2026-12`.
