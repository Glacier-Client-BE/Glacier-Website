// Glacier Client site entry. Native ES modules, no bundler.
import { initShell, run } from './lib/shell.js?v=20261115202833';
import { initScene } from './lib/scene.js?v=20261115202833';
import { initData } from './lib/data.js?v=20261115202833';
import { initMods, initFaq, initToc, initGallery, initSearch } from './lib/pages.js?v=20261115202833';

initShell();
run(initData, initMods, initFaq, initToc, initGallery, initSearch, initScene);
