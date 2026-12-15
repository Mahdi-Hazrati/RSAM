# Publishing RSAM on GitHub Pages

Target page — https://mahdi.is-a.dev/RSAM/  
Target repository — https://github.com/Mahdi-Hazrati/RSAM

## راه‌اندازی سریع

۱. فایل نهایی را از حالت فشرده خارج کن. یک مخزن عمومی خالی به نام دقیق `RSAM` در حساب `Mahdi-Hazrati` بساز. از داخل پوشه‌ای که `README.md` و `docs` کنار هم هستند، فایل‌ها را در ریشهٔ مخزن قرار بده. خود ZIP را به‌عنوان تنها فایل مخزن بارگذاری نکن.

۲. در تنظیمات مخزن، `Settings → Pages → Build and deployment` را باز کن. گزینهٔ `Deploy from a branch` را انتخاب کن، شاخهٔ `main` و پوشهٔ `/docs` را تنظیم و ذخیره کن.

۳. فیلد `Custom domain` را در این مخزن خالی بگذار. اگر دامنهٔ مذکور در سایت اصلی GitHub Pages حسابت ثبت شده، سایت پروژه از آن ارث می‌برد. اگر دامنه از میزبان دیگری سرو می‌شود، محتوای پوشهٔ `docs` را به مسیر ایستای `RSAM/` در همان سایت منتقل کن. دامنهٔ اصلی را دوباره به این مخزن متصل نکن.

۴. بعد از انتشار، آدرس بالا، لینک مقاله و فایل نقشهٔ سایت را باز کن. بخش پایانی این راهنما مراحل معرفی به موتور جست‌وجو را توضیح می‌دهد.

## Before publishing

Review the draft, byline and disclosure on page 13. Decide what reuse permissions you want to grant. Confirm the repository slug and the domain. No custom-domain or DNS change is required for a project that already inherits its user site. The canonical URL, PDF link and citation metadata assume the exact path and case shown above.

## Upload from a local checkout

If the repository does not yet exist, create an empty public repository named `RSAM` under `Mahdi-Hazrati`. Leave initialization with a README and license unchecked. Extract the archive and open a terminal in its RSAM folder. The following commands apply to a new repository only.

```sh
git init -b main
git add .
git status --short
git commit -m "Add RSAM 0.2 research manuscript, reproducibility package and browser lab"
git remote add origin https://github.com/Mahdi-Hazrati/RSAM.git
git push -u origin main
```

For an existing repository, review its current contents and merge the new files through a branch. Keep its history. GitHub Desktop can also publish the extracted directory. The paper, scripts, records and website should all appear at the top level, with `docs/index.html` directly below `docs`.

## Activate the website

1. Open the RSAM repository’s **Settings → Pages**.
2. Select **Deploy from a branch**, **main**, **/docs** and **Save**.
3. Leave the project’s custom domain blank. No site build command is needed. The site uses relative asset links, so the same files can be served under the project prefix.
4. Check the Pages deployment and its **Visit site** link. If the main user site uses `mahdi.is-a.dev` as its GitHub Pages custom domain, it normally serves this project at `https://mahdi.is-a.dev/RSAM/`.
5. If the link resolves only at `mahdi-hazrati.github.io/RSAM/` and the domain is hosted separately, serve the contents of `docs/` at the existing host’s `/RSAM/` path. For a Next.js site that copies public files, this can be `public/RSAM/` with an explicit route or host rewrite from `/RSAM/` to `/RSAM/index.html` as needed. Check both `/RSAM` and `/RSAM/`. Keep a single indexable origin. An HTML canonical tag alone cannot configure routing.
6. If the public URL must change, replace the absolute URL in the HTML, sitemap, citation files and README. Update the URL checks as well. A GitHub Pages CNAME accepts a hostname only. Do not enter a URL path in the field.

## Repository appearance

Suggested description — Antipodal residue steering for rounded LWE public-key encryption. Generate test keys, run benchmarks in your browser and reproduce the research with Python and C++.

Suggested topics — `cryptography`, `lattice-cryptography`, `learning-with-errors`, `public-key-encryption`, `post-quantum-cryptography`, `research-paper`, `reproducible-research`, `python`, `cpp`, `javascript`.

Set the repository website to the final working page. Use `docs/rsam-social.png` for the repository social preview if desired. Pin the repository to the author profile and link to it from the main site’s projects page.

## Verify and submit

- Run `python tools/check_site.py` for a local verification. After deployment, run `python tools/check_site.py --live` to test public URLs from your network.
- Open the #lab and #benchmark links directly under /RSAM/. Generate a test key, run the quick comparison and inspect a downloaded report. Verify the three-selector run reports 5,760 checked pairs for dimension 128. Confirm the repository's main branch ZIP link works for signed-out visitors.
- Confirm the landing page is accessible while signed out. The complete abstract, paper title, author and links should be present with JavaScript turned off. Verify PDF text selection and URL case.
- Review the origin’s `https://mahdi.is-a.dev/robots.txt` for rules affecting the project. A nested `/RSAM/robots.txt` cannot govern the origin. If you control the existing root file you may append `Sitemap: https://mahdi.is-a.dev/RSAM/sitemap.xml` to it. Preserve all unrelated instructions.
- In the verified Google Search Console property, submit `https://mahdi.is-a.dev/RSAM/sitemap.xml`. Inspect the canonical landing URL, test it live, and request indexing once the site passes. Check the selected canonical and crawl reports later.
- Verify structured data with the Schema.org validator. Check link cards on social platforms after the image is publicly available. A scholarly draft is not guaranteed a rich result, inclusion in Google Scholar or a ranking.
- Keep the URL stable. Add genuine links from the author’s site and publications. Update dates only for real changes. Do not present measurements as a security rating.
- If the paper is revised, retain the original dated PDF, update citations and visible abstract, refresh the research ZIP, rerun checks, and keep the new measurements separately identifiable.

## Official guidance

[GitHub publication sources](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Custom domain inheritance](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/about-custom-domains-and-github-pages) · [Google Search essentials](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) · [Scholar inclusion guidance](https://scholar.google.com/intl/en/scholar/inclusion.html) · [Google sitemap guidance](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
