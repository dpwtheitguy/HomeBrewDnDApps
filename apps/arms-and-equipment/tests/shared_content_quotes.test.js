'use strict';
// Execute the actual shop quote function; raw economy metadata must not override
// the new canonical guide contract or turn an unspecified variant into a quote.
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const root=path.resolve(__dirname,'../../..'),code=fs.readFileSync(path.join(root,'apps/arms-and-equipment/web/merchants.js'),'utf8');
const context={standardMerchantPrices:new Map([['mapped:test',999]])};vm.createContext(context);
vm.runInContext(code.slice(code.indexOf('function merchantPrice('),code.indexOf('function renderMerchant(')),context);
const quote=item=>context.merchantPrice({},'',item);
assert.equal(quote({id:'mapped:test',content_value:{quote_status:'reference_value'},market_price:{quote_status:'reference_value',standard_value_cp:200,base_cost_gp:'999'}}),200);
for(const status of ['requires_variant','dm_only'])assert.strictEqual(quote({id:'mapped:test',content_value:{quote_status:status},market_price:{quote_status:status,standard_value_cp:null,base_cost_gp:'50'}}),null);
assert.equal(quote({id:'legacy:test',market_price:{base_cost_gp:'2'}}),200,'historical read-only quotes retain compatibility');
const variants=JSON.parse(fs.readFileSync(path.join(root,'shared/content/item-variants.json'),'utf8')).families;
for(const [id,family]of Object.entries(variants)){
 assert.strictEqual(quote({id,content_value:{quote_status:family.quote_status},market_price:{quote_status:family.quote_status,base_cost_gp:'50'}}),null);
 assert.equal(family.variants.length,6);
 for(const variant of family.variants)assert(Number.isSafeInteger(variant.guide_value_cp)&&variant.guide_value_cp>0);
}
console.log('PASS actual merchant quotes use canonical guide values; variant/DM-only records cannot leak a scalar quote; legacy readonly compatibility retained.');
