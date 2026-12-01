import test from 'node:test';
import assert from 'node:assert/strict';
import {publicPath} from './hosted-rendering-diagnostic.mjs';
test('live diagnostic request scope is exact own-site published files',()=>{
 const files={'index.html':'a','data/transit/records.json':'b'};
 const base='https://jeremyhennessy.github.io/HalifaxData/';
 assert.equal(publicPath(base,files),'index.html');
 assert.equal(publicPath(base+'data/transit/records.json?x=1',files),'data/transit/records.json');
 for(const url of ['https://example.org/HalifaxData/index.html','https://jeremyhennessy.github.io/other/index.html',
  base+'data/private.json',base+'../index.html',base+'data/transit/%72ecords.json',
  'https://jeremyhennessy.github.io:444/HalifaxData/index.html','https://user@jeremyhennessy.github.io/HalifaxData/index.html'])
  assert.equal(publicPath(url,files),null);
});
