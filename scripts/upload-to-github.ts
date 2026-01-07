import { Octokit } from '@octokit/rest';
import * as fs from 'fs';
import * as path from 'path';

let connectionSettings: any;

async function getAccessToken() {
  if (connectionSettings && connectionSettings.settings.expires_at && new Date(connectionSettings.settings.expires_at).getTime() > Date.now()) {
    return connectionSettings.settings.access_token;
  }
  
  const hostname = process.env.REPLIT_CONNECTORS_HOSTNAME;
  const xReplitToken = process.env.REPL_IDENTITY 
    ? 'repl ' + process.env.REPL_IDENTITY 
    : process.env.WEB_REPL_RENEWAL 
    ? 'depl ' + process.env.WEB_REPL_RENEWAL 
    : null;

  if (!xReplitToken) {
    throw new Error('X_REPLIT_TOKEN not found');
  }

  connectionSettings = await fetch(
    'https://' + hostname + '/api/v2/connection?include_secrets=true&connector_names=github',
    {
      headers: {
        'Accept': 'application/json',
        'X_REPLIT_TOKEN': xReplitToken
      }
    }
  ).then(res => res.json()).then(data => data.items?.[0]);

  const accessToken = connectionSettings?.settings?.access_token || connectionSettings.settings?.oauth?.credentials?.access_token;

  if (!connectionSettings || !accessToken) {
    throw new Error('GitHub not connected');
  }
  return accessToken;
}

async function getGitHubClient() {
  const accessToken = await getAccessToken();
  return new Octokit({ auth: accessToken });
}

const IGNORE_PATTERNS = [
  'node_modules',
  '.git',
  '__pycache__',
  '.pyc',
  '.pyo',
  '.replit',
  '.cache',
  '.upm',
  'replit.nix',
  '.config',
  'generated-icon.png',
  '.breakpoints',
  'package-lock.json',
  '.pythonlibs',
  'poetry.lock',
  'attached_assets',
  '.env',
  'dist',
  'build',
  '.local'
];

function shouldIgnore(filePath: string): boolean {
  for (const pattern of IGNORE_PATTERNS) {
    if (filePath.includes(pattern)) return true;
  }
  return false;
}

function getAllFiles(dir: string, baseDir: string = dir): string[] {
  const files: string[] = [];
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    const relativePath = path.relative(baseDir, fullPath);
    
    if (shouldIgnore(relativePath)) continue;
    
    if (entry.isDirectory()) {
      files.push(...getAllFiles(fullPath, baseDir));
    } else {
      files.push(relativePath);
    }
  }
  
  return files;
}

async function main() {
  const repoName = 'ai-finance-assistant';
  const baseDir = process.cwd();
  
  console.log('Getting GitHub client...');
  const octokit = await getGitHubClient();
  
  const { data: user } = await octokit.users.getAuthenticated();
  console.log(`Authenticated as: ${user.login}`);
  
  // Check if repo is empty
  let isEmpty = true;
  try {
    await octokit.repos.getContent({
      owner: user.login,
      repo: repoName,
      path: ''
    });
    isEmpty = false;
  } catch (e: any) {
    if (e.status === 404) {
      isEmpty = true;
    }
  }
  
  if (isEmpty) {
    console.log('Repository is empty, initializing with README...');
    await octokit.repos.createOrUpdateFileContents({
      owner: user.login,
      repo: repoName,
      path: 'README.md',
      message: 'Initial commit',
      content: Buffer.from('# AI Finance Assistant\n\nMulti-agent financial advisory system with LangGraph, RAG, and real-time market data.\n').toString('base64')
    });
    console.log('README created!');
  }
  
  console.log('Getting all files...');
  const files = getAllFiles(baseDir);
  console.log(`Found ${files.length} files to upload`);
  
  // Get latest commit
  const { data: ref } = await octokit.git.getRef({
    owner: user.login,
    repo: repoName,
    ref: 'heads/main'
  });
  let latestCommitSha = ref.object.sha;
  
  const { data: commit } = await octokit.git.getCommit({
    owner: user.login,
    repo: repoName,
    commit_sha: latestCommitSha
  });
  let treeSha = commit.tree.sha;
  
  console.log('Creating blobs for each file...');
  const treeItems: Array<{path: string; mode: '100644'; type: 'blob'; sha: string}> = [];
  
  for (let i = 0; i < files.length; i++) {
    const file = files[i];
    const filePath = path.join(baseDir, file);
    
    try {
      const content = fs.readFileSync(filePath);
      const base64Content = content.toString('base64');
      
      const { data: blob } = await octokit.git.createBlob({
        owner: user.login,
        repo: repoName,
        content: base64Content,
        encoding: 'base64'
      });
      
      treeItems.push({
        path: file,
        mode: '100644',
        type: 'blob',
        sha: blob.sha
      });
      
      if ((i + 1) % 10 === 0 || i === files.length - 1) {
        console.log(`  Uploaded ${i + 1}/${files.length} files...`);
      }
    } catch (err: any) {
      console.log(`  Skipping ${file}: ${err.message}`);
    }
  }
  
  console.log('Creating tree...');
  const { data: tree } = await octokit.git.createTree({
    owner: user.login,
    repo: repoName,
    tree: treeItems,
    base_tree: treeSha
  });
  
  console.log('Creating commit...');
  const { data: newCommit } = await octokit.git.createCommit({
    owner: user.login,
    repo: repoName,
    message: 'AI Finance Assistant - Full codebase upload',
    tree: tree.sha,
    parents: [latestCommitSha]
  });
  
  console.log('Updating main branch...');
  await octokit.git.updateRef({
    owner: user.login,
    repo: repoName,
    ref: 'heads/main',
    sha: newCommit.sha,
    force: true
  });
  
  console.log(`\nSuccess! Code uploaded to GitHub:`);
  console.log(`https://github.com/${user.login}/${repoName}`);
}

main().catch(console.error);
