// JavaScript implementations of JSON for the differential harness, behind the driver line
// protocol (harness/differential/core.py):
//
//     node driver.mjs <implementation> <file>...
//
// `json` is the engine's own JSON.parse (V8). An implementation from an npm package of
// package-lock.json loads it from build/differential/node (NODE_PATH is not used: packages are
// imported by absolute path from DIFF_NODE_MODULES). A thrown error of the library's own error
// type is a rejection, any other exception a crash. The value shape is that of
// drivers/json.h.
import { readFileSync, writeSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const modules = process.env.DIFF_NODE_MODULES;

const hex = (text) => Buffer.from(text, 'utf8').toString('hex');

// Input that is not UTF-8 is rejected before JSON.parse sees it; a byte-order mark is kept,
// so the parser decides about it.
class Rejection extends Error {}
const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
function strictUtf8(data) {
  try {
    return decoder.decode(data);
  } catch {
    throw new Rejection('not UTF-8');
  }
}

// JSON ------------------------------------------------------------------------------------

function jsonTree(value) {
  if (value === null) return { null: true };
  if (typeof value === 'boolean') return { bool: value };
  if (typeof value === 'number') return { number: String(value) };
  if (typeof value === 'string') return { string: hex(value) };
  if (Array.isArray(value)) return { array: value.map(jsonTree) };
  return { object: Object.keys(value).map((key) => [hex(key), jsonTree(value[key])]) };
}

function decodeJSON(data) {
  return jsonTree(JSON.parse(strictUtf8(data)));
}

// Driver ----------------------------------------------------------------------------------

const implementations = {
  json: { decode: decodeJSON, rejects: (e) => e instanceof SyntaxError || e instanceof Rejection },
};

const clean = (text) => String(text).replace(/[\t\n\r]/g, ' ').slice(0, 300);

async function main() {
  const [name, ...paths] = process.argv.slice(2);
  const implementation = implementations[name];
  if (!implementation) {
    process.stderr.write(`unknown implementation ${name}\n`);
    process.exit(2);
  }
  if (implementation.load) await implementation.load();
  for (const [index, path] of paths.entries()) {
    let line;
    let data;
    try {
      data = readFileSync(path);
    } catch {
      line = `${index}\treject\tcannot read file`;
    }
    if (data !== undefined) {
      try {
        line = `${index}\tok\t${JSON.stringify(implementation.decode(data))}`;
      } catch (error) {
        const kind = implementation.rejects(error) ? 'reject' : 'crash';
        line = `${index}\t${kind}\t${kind === 'crash' ? 'js exception: ' : ''}${clean(error && error.message)}`;
      }
    }
    writeSync(1, `${line}\n`); // synchronous, so a crash is charged to the right input
  }
}

main();
