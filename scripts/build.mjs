import { cp, mkdir, rm } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const output = join(root, 'dist');
const paths = [
  '.nojekyll',
  '404.html',
  'index.html',
  'robots.txt',
  'sitemap.xml',
  'styles',
  'scripts/site.js',
  'research',
  'essays',
  'life',
  'en',
  'images/Profile.png',
  'images/research-family.png',
  'images/research-computation.png',
  'images/research-health.png',
  'images/culture-cosmos.png',
  'images/loopy-cutout.png',
  'images/academic-journey.webp',
  'images/academic-journey-en.webp',
  'images/publication-ai.webp',
  'images/publication-agent-based-modeling.webp',
  'images/publication-fertility-discourse.webp',
  'images/publication-one-person-households.webp',
  'images/publication-health-transmission.webp',
  'images/favicon.ico',
  'images/og.png',
  'assets/生成式人工智能与社会科学研究范式拓展_华杰.pdf',
  'assets/基于主体的建模与人口学方法谱系扩展_华杰.pdf',
  'assets/中国互联网生育议题何以构建_李婷.pdf',
  'assets/中国单人户分布格局时空演变的三大特征及其影响因素_李婷.pdf',
  'assets/健康行为代际传递模式的社会...CHNS2015的实证研究_洪岩璧.pdf'
];

await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });

for (const relativePath of paths) {
  const source = join(root, relativePath);
  const destination = join(output, relativePath);
  await mkdir(dirname(destination), { recursive: true });
  await cp(source, destination, { recursive: true });
}

console.log(`Built ${paths.length} site paths into dist/`);
