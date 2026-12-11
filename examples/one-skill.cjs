#!/usr/bin/env node
'use strict';

// This example only prints instructions or checks a reply. It never runs the command.
const {trialIds,trialAgents,skillTrial,checkTrial}=require('../studio/company.js');

const usage=[
  'node examples/one-skill.cjs SKILL AGENT [--sample | --check]',
  'node examples/one-skill.cjs --self-test',
  'Skills  '+trialIds.join(', '),
  'Agents  '+trialAgents.join(', '),
  'Use --check with a single JSON object on standard input.'
].join('\n');

function selfTest(){
  let count=0;
  for(const id of trialIds){
    for(const host of trialAgents){
      const {sample}=skillTrial(id,host);
      const invalid=JSON.parse(sample);
      const field=Object.keys(invalid)[0];
      invalid[field]=typeof invalid[field]==='number' ? invalid[field]+1 : 'INCORRECT';
      if(!checkTrial(id,sample).ok || checkTrial(id,JSON.stringify(invalid)).ok){
        throw new Error('Unexpected checker result for '+id+' / '+host);
      }
      count++;
    }
  }
  console.log(count+' samples matched, '+count+' altered answers rejected. No agents or models ran.');
}

async function main(args){
  if(args.length===1 && args[0]==='--self-test') return selfTest();
  if(args.length===1 && args[0]==='--help') return console.log(usage);
  const [id,agent,mode]=args;
  if(args.length>3 || !trialIds.includes(id) || !trialAgents.includes(agent) ||
     ![undefined,'--sample','--check'].includes(mode)) throw new Error(usage);
  const trial=skillTrial(id,agent);
  if(mode==='--sample') return console.log(trial.sample);
  if(mode==='--check'){
    let raw='';
    process.stdin.setEncoding('utf8');
    for await(const part of process.stdin){
      raw+=part;
      if(raw.length>4096) break;
    }
    const result=checkTrial(id,raw);
    console.log(result.message);
    if(!result.ok) process.exitCode=1;
    return;
  }
  console.log([
    trial.title+' / '+trial.host,trial.source,
    'In a fresh Git repository',trial.install,'Look for '+trial.path,
    'In a new '+trial.host+' session',trial.prompt,
    'To check a reply, pipe the JSON object into',
    'node examples/one-skill.cjs '+id+' '+agent+' --check',
    'For your own project, replace the brackets in this separate prompt',trial.template
  ].join('\n\n'));
}

main(process.argv.slice(2)).catch(error=>{
  console.error(error.message);
  process.exitCode=2;
});
