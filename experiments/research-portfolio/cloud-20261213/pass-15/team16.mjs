import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, mkdir, writeFile, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { stripTypeScriptTypes } from 'node:module';

const hash = data => createHash('sha256').update(data).digest('hex');
const sources = await Promise.all(process.argv.slice(2).map(p => readFile(p, 'utf8')));
assert.deepEqual(sources.map(hash), [
  'd183a9bedd1e267624fe46cc963fd79374727cc4365f335af5b83f717fe73ab9',
  'e6f36d5cf33a7f59d2721f2e78d67c80a6c6e17b59820666f814a1d2ef6caab4',
]);
const [team, types] = sources;
const constants = types.match(/^export const TEAM_CONTEXT_(SCHEMA_VERSION|KNOWN_MANIFEST_FIELDS) = .*;$/gm);
assert.equal(constants.length, 2);
const code = `
import path from 'node:path';
import { existsSync as pathExists, readFileSync, readdirSync } from 'node:fs';
const readFileSafe = p => readFileSync(p, 'utf8');
const listDirs = p => readdirSync(p, {withFileTypes:true}).filter(x => x.isDirectory()).map(x => x.name);
const listFilesRecursive = p => readdirSync(p, {recursive:true});
const YAML = JSON;
const log = {debug() {}};
` + constants.join('\n') + '\n' + team.split('\n').slice(105, 190).join('\n');
const load = text => import('data:text/javascript;base64,' + Buffer.from(stripTypeScriptTypes(text)).toString('base64'));
const strict = await load(code);
const baseline = await load(code.replace('if (unknownFields.length > 0)', 'if (false)'));
for (const order of ['AB', 'BA']) {
  for (const arm of order) {
    const resolver = arm === 'A' ? baseline : strict;
    let errors = 0;
    for (let seed = 0; seed < 5; seed++) {
      const root = await mkdtemp(path.join(tmpdir(), 'snapshot-'));
      try {
        const name = 'fixture-'+seed;
        const dir = path.join(root, 'skills', name);
        const rules = path.join(root, 'governance');
        await mkdir(rules);
        await writeFile(path.join(rules, 'policy.md'), name);
        let last, lastExpected;
        for (const stage of ['initial', 'update', 'delete', 'restore', 'invalid_schema',
                             'unknown_field', 'recover', 'idempotent']) {
          const content = name + (stage === 'idempotent' ? 'recover' : stage);
          const manifest = stage === 'invalid_schema' ? {schemaVersion:2} : {schemaVersion:1};
          if (stage === 'unknown_field') manifest.extra = 1;
          await writeFile(path.join(root, 'team-context.yaml'), JSON.stringify(manifest));
          if (stage === 'delete') await rm(dir, {recursive:true});
          else {
            await mkdir(dir, {recursive:true});
            await writeFile(path.join(dir, 'SKILL.md'), content);
          }
          const rejected = ['invalid_schema', 'unknown_field'].includes(stage);
          const prior = last;
          let snapshot;
          try {
            snapshot = await resolver.resolveTeamContextSnapshot(root);
          } catch (e) {
            assert(rejected);
            assert.match(e.message, stage === 'invalid_schema' ? /unsupported schemaVersion/ : /unknown top-level/);
          }
          if (snapshot) {
            const skills = [];
            for (const skill of snapshot.skills) {
              skills.push([skill.name, hash(await readFile(path.join(skill.sourcePath, 'SKILL.md')))]);
            }
            const rules = [];
            for (const file of snapshot.governanceFiles) {
              rules.push([file.name, hash(await readFile(file.sourcePath))]);
            }
            last = JSON.stringify([snapshot.schemaVersion, skills, rules]);
          }
          if (!rejected) lastExpected = JSON.stringify([1, stage === 'delete' ? [] : [[name, hash(content)]],
                                                       [['policy.md', hash(name)]]]);
          if (last !== lastExpected || !!snapshot === rejected) errors++;
          if (arm === 'B' && (rejected || stage === 'idempotent')) assert.equal(last, prior);
        }
      } finally {
        await rm(root, {recursive:true, force:true});
      }
    }
    console.log(order, arm, errors);
    assert.equal(errors, arm === 'A' ? 5 : 0);
  }
}
