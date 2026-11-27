// The dialog signal must use the existing controller without owning its lifecycle.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../assets/js/motion.js',import.meta.url),'utf8');
const {default:present}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const root={};let calls=0,disposed=0;
globalThis.window={BMTMotion:{present(value){assert.equal(value,root);calls++;},dispose(){disposed++;}}};
const controller=window.BMTMotion;
const cleanup=present({data:{present:'monitor'},parentElement:{closest(selector){assert.equal(selector,'.st-key-monitor_detail_body');return root;}}});
assert.equal(calls,1);assert.equal(disposed,0);assert.equal(window.BMTMotion,controller);
assert.equal(cleanup,undefined,'Portal signal must never dispose the shared page controller');
delete window.BMTMotion;
assert.doesNotThrow(()=>present({data:{present:'monitor'},parentElement:{closest(){return root;}}}));
console.log('Dialog motion signal: one existing controller, no observer or lifecycle ownership.');
