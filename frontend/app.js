// All mutations go through the backend. UI guards are convenience only.
const $ = (id) => document.getElementById(id);
const navGroups = [
 ['General', [['Dashboard','dashboard'],['Documents','documents'],['My Workspace','briefcase']]],
 ['Document management', [['Active Storage','database'],['Controlled Vault','lock','Controlled Original Vault'],['Revision Management','branch']]],
 ['Preservation & archiving', [['Archive Master Management','archive'],['Historic Archive','history'],['Signature Management','signature'],['Original Migration','migration']]],
 ['System', [['Audit Logs','audit'],['Administration','settings']]]
];
const iconPaths = {
 dashboard:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 documents:'<rect x="8" y="3" width="13" height="15" rx="2"/><path d="M16 18v3H3V7h5"/>', briefcase:'<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V3h8v4M3 13h18M10 13v2h4v-2"/>', database:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>', lock:'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/>', branch:'<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M6 7v10M18 7c0 7-12 3-12 10"/>', archive:'<rect x="3" y="3" width="18" height="5" rx="1"/><path d="M5 8v13h14V8M9 12h6"/>', history:'<path d="M3 12a9 9 0 1 1 3 7M3 5v7h7M12 7v5l4 2"/>', signature:'<path d="M4 20h16M5 15l11-11 4 4L9 19H5zM13 7l4 4"/>', migration:'<path d="M3 7h17l-4-4M21 17H4l4 4M20 7l-4 4M4 17l4-4"/>', audit:'<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 3h6v4H9zM9 11h6M9 15h6"/>', settings:'<circle cx="12" cy="12" r="3"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4M5 5l3 3m8 8 3 3M5 19l3-3m8-8 3-3"/>'
};
function navIcon(key){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.6');svg.setAttribute('stroke-linecap','round');svg.setAttribute('stroke-linejoin','round');svg.innerHTML=iconPaths[key];return svg;}
function renderNav(){const nav=$('nav');nav.replaceChildren();for(const [title,items] of navGroups){const group=element('div',undefined,nav,'nav-group');element('div',title,group,'nav-heading');for(const [name,key,display] of items){if(name==='Administration'&&!can('manage_users')&&!can('manage_roles'))continue;const b=button(group,undefined,async()=>{page=name;document.querySelector("main").scrollTop=0;selectedDocument=null;selectedIssue=null;await render();},page===name);b.append(navIcon(key));element('span',display||name,b);if(page===name)b.setAttribute('aria-current','page');}}}

let page = 'Documents';
let selectedDocument = null;
let selectedIssue = null;
let tab = 'Overview';
let busy = false;
let session = null;
const role = () => session?.username;
const can = (p) => session?.permissions.includes(p);
const label = (value) => String(value ?? '—').replaceAll('_', ' ');

function element(tag, text, parent, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    if (parent) parent.append(node);
    return node;
}

function message(text, error = false) {
    $('message').textContent = text;
    $('message').className = error ? 'error' : 'success';
}

function run(action) {
    return async () => {
        if (busy) return;
        busy = true;
        message('');
        try { await action(); }
        catch (error) { message(error.message, true); }
        finally { busy = false; }
    };
}

function button(parent, text, action, active = false) {
    const node = element('button', text, parent, active ? 'active' : '');
    node.onclick = run(action);
    return node;
}

function headers() {
    return { Authorization: `Bearer ${session?.token}`, 'Content-Type': 'application/json' };
}

async function api(path, method = 'GET', data) {
    const response = await fetch(`/api/${path}`, {
        method,
        headers: headers(),
        body: data === undefined ? undefined : JSON.stringify(data),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : JSON.stringify(result.detail));
    return result;
}

function revisionLabel(index) {
    let result = '';
    while (index > 0) {
        index -= 1;
        result = String.fromCharCode(65 + index % 26) + result;
        index = Math.floor(index / 26);
    }
    return result;
}

function panel(parent, title) {
    const node = element('section', undefined, parent);
    element('h2', title, node);
    return node;
}

function table(parent, headings, rows) {
    const node = element('table', undefined, parent);
    const head = element('tr', undefined, element('thead', undefined, node));
    headings.forEach((heading) => element('th', heading, head));
    const body = element('tbody', undefined, node);
    if (!rows.length) { const cell=element('td','No records to display.',element('tr',undefined,body),'muted empty-cell');cell.colSpan=headings.length; }
    for (const values of rows) {
        const row = element('tr', undefined, body);
        for (const [index,value] of values.entries()) {
            const cell = element('td', undefined, row);
            if (typeof value === 'function') value(cell);
            else if (['Status','Phase','Flag','Role'].includes(headings[index]) && value && value !== '—') { const chip=element('span',value,cell,'status-chip'); chip.dataset.state=String(value).toLowerCase().replaceAll(' ','-'); } else cell.textContent = value ?? '—';
        }
    }
}

function metrics(parent, values) {
    const grid = element('div', undefined, parent, 'grid');
    for (const [name, value] of values) {
        const card = element('div', undefined, grid, 'metric');
        element('small', name, card);
        element('strong', value ?? '—', card);
    }
}

async function openDocument(id, issue = null) {
    document.querySelector('main').scrollTop=0;
    selectedDocument = id;
    selectedIssue = issue;
    page = 'Documents';
    tab = 'Overview';
    await render();
}

function createForm(parent) {
    if (!can('create')) return;
    const box = panel(parent, 'Create document');
    const actions = element('div', undefined, box, 'actions');
    const number = element('input', undefined, actions);
    number.placeholder = 'Document number';
    number.setAttribute('aria-label', 'Document number');
    const title = element('input', undefined, actions);
    title.placeholder = 'Document title';
    title.setAttribute('aria-label', 'Document title');
    button(actions, 'Create document', async () => {
        const result = await api('documents', 'POST', { number: number.value.trim(), title: title.value.trim() });
        await openDocument(result.id, result.issue_id);
        message('Document created. Upload a working file before submitting.');
    });
}

async function download(file) {
    const response = await fetch(`/api/files/${file.id}/download`, { headers: headers() });
    if (!response.ok) throw new Error((await response.json()).detail);
    const url = URL.createObjectURL(await response.blob());
    const link = element('a', undefined, document.body);
    link.href = url;
    link.download = file.name;
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function fileTable(parent, files, issue) {
    table(parent, ['File name', 'Role', 'Storage location', 'Integrity', 'Actions'], files.map((file) => [
        file.name, file.role==='working' ? (file.is_current_working ? 'Current working file' : file.working_kind==='source_clone' ? 'Source clone' : 'Previous working file') : label(file.role), ({vault:'Controlled Original Vault',workspace:'Workspace',archive:'Preservation Storage',signatures:'Signature Repository',migration:'Migration Workspace',replicas:'Replica Repository'})[file.storage_path.split('/')[0]] || 'Managed storage', (cell) => { const state=file.integrity_status||'not_checked';element('span',({verified:'Verified',failed:'Failed',not_checked:'Not checked',unavailable:'Unavailable'})[state],cell,state==='failed'?'error':state==='verified'?'success':'muted');if(file.can_download){const d=element('details',undefined,cell);element('summary','File details',d);element('small','SHA-256: '+file.checksum,d,'checksum');button(d,'Copy hash',async()=>navigator.clipboard.writeText(file.checksum));} },
        (cell) => {
            if(file.can_download && file.integrity_status!=='failed') button(cell, 'Download', () => download(file)); else element('span',file.integrity_status==='failed'?'Integrity failure':'Restricted access',cell,'muted');
            if(file.role==='migration_candidate' && file.can_transfer) button(cell,'Transfer original status',async()=>{if(!await confirmDialog('Confirm assessed format transfer? Former original will be retained.'))return;await api(`files/${file.id}/transfer-original`,'POST');await render();message('Original status transferred');});
            if(file.role==='viewing_copy') button(cell,'Assessment',async()=>{const a=await api(`files/${file.id}/assessment`);message(a?`${a.fidelity}: ${a.purpose} — ${a.assessment} (${a.assessor})`:'No assessment record');});
            if (can('replica') && file.can_download && file.integrity_status!=='failed' && file.role === 'original') {
                button(cell, 'Create clone', async () => {
                    await api(`files/${file.id}/replica`, 'POST', { fidelity: 'clone' });
                    await render();
                    message('Verified clone created.');
                });
                if(can('approve')) button(cell,'Assess replica',async()=>{
                    const box=panel(parent,'Human-assessed replica');const select=element('select',undefined,box);for(const f of ['equivalent','essential']){const o=element('option',f,select);o.value=f;}
                    const purpose=element('input',undefined,box);purpose.placeholder='Intended purpose';const assessment=element('textarea',undefined,box);assessment.placeholder='Assessment and information loss';const upload=element('input',undefined,box);upload.type='file';
                    button(box,'Save assessment',async()=>{const f=upload.files[0];if(!f||f.size>10*1024*1024)throw Error('Choose a file up to 10 MiB');const content=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(f);});await api(`files/${file.id}/replica`,'POST',{fidelity:select.value,purpose:purpose.value,assessment:assessment.value,name:f.name,content});await render();message('Replica assessment saved');});button(box,'Cancel',async()=>box.remove());
                });
            }
        },
    ]));
    if (!files.length) element('p', 'No files yet.', parent, 'muted');
}

function uploadForm(parent, issue) {
    if (!can('edit') || role() !== issue.author || issue.status !== 'in_preparation') return;
    const box = panel(parent, 'Working file');
    element('p', 'Upload a real file (up to 10 MiB). The latest working file becomes the approved original.', box);
    const input = element('input', undefined, box);
    input.type = 'file';
    input.setAttribute('aria-label', 'Working file');
    button(box, 'Upload file', async () => {
        const file = input.files[0];
        if (!file) throw new Error('Choose a file first.');
        if (file.size > 10 * 1024 * 1024) throw new Error('File exceeds 10 MiB.');
        const content = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1]);
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
        await api(`issues/${issue.id}/working-file`, 'POST', { name: file.name, content, encoding: 'base64' });
        await render();
        message('Working file saved. You can now submit for review.');
    });
}

async function workflow(parent, doc, issue, files, issues) {
    const box = panel(parent, 'Workflow actions');
    const records = await api(`issues/${issue.id}/records`);
    let policyDirty=false;
    if(can('approve')&&['in_preparation','in_review','approved'].includes(issue.status)){const policy=element('div',undefined,box,'actions');const sigLabel=element('label',undefined,policy);const sig=element('input',undefined,sigLabel);sig.type='checkbox';sig.checked=records.slice().reverse().find(r=>r.kind==='signature_policy')?.details==='required';sigLabel.append(' Require signature');const restrictedLabel=element('label',undefined,policy);const restricted=element('input',undefined,restrictedLabel);restricted.type='checkbox';restricted.checked=records.slice().reverse().find(r=>r.kind==='protection_policy')?.details==='restricted';restrictedLabel.append(' Restrict file access');const revPolicy=element('select',undefined,policy);for(const v of ['simplified','formal']){const o=element('option',label(v),revPolicy);o.value=v;}revPolicy.value=records.slice().reverse().find(r=>r.kind==='revision_policy')?.details||'simplified';for(const x of [sig,restricted,revPolicy])x.onchange=()=>{policyDirty=true;message('Unsaved policy changes — save policy before workflow actions');};button(policy,'Save policy',async()=>{await api(`issues/${issue.id}/policy`,'POST',{signature_required:sig.checked,restricted:restricted.checked,revision_policy:revPolicy.value});await render();message('Policy saved');});}
    if(issue.previous_id&&issue.status==='in_preparation'&&issue.author===role()){
        const formal=records.slice().reverse().find(r=>r.kind==='revision_policy')?.details==='formal';
        const saved=records.slice().reverse().find(r=>r.kind==='revision_notice')?.details||'';
        element('h3',formal?'Formal revision notice':'Simplified revision notice',box);
        const fields={};let prior={};try{prior=JSON.parse(saved)||{};}catch{}
        for(const [k,t] of formal?[['change','Change'],['location','Location'],['reason','Reason (if needed)'],['impact','Consequences'],['effective','Effective timing']]:[['change','Change summary']]){element('label',t,box,'fieldlabel');const x=element('textarea',undefined,box);x.value=formal?(prior[k]||''):(prior.change||saved);fields[k]=x;}
        button(box,'Save revision notice',async()=>{await api(`issues/${issue.id}/records`,'POST',{kind:'revision_notice',details:formal?JSON.stringify(Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value]))):fields.change.value});message('Revision notice saved');});
    }

    const actions = element('div', undefined, box, 'actions');
    const working = files.some((file) => file.role === 'working');
    const open = issues.some((item) => ['in_preparation', 'in_review', 'approved'].includes(item.status));
    function action(name, title) {
        return button(actions, title, async () => {
            if(policyDirty)throw Error('Save policy changes before continuing');
            const path = name === 'revise' ? 'revise' : `transition/${name}`;
            const result = await api(`issues/${issue.id}/${path}`, 'POST');
            if (name === 'revise') selectedIssue = result.issue_id;
            await render();
            message(`${title}: completed successfully.`);
        });
    }
    if (can('submit') && issue.author === role() && issue.status === 'in_preparation') {
        action('submit', 'Submit for review').disabled = !working;
        if (!working) element('p', 'Upload a working file to enable submission.', box, 'muted');
    }
    if ((can('approve') || can('reject')) && issue.status === 'in_review') {
        if (can('approve')) action('approve', 'Approve & check in original');
        if (can('reject')) action('reject', 'Return for changes');
    }
    if (can('release') && issue.status === 'approved') action('release', 'Release revision');
    if (can('revise') && issue.id === doc.current_issue && issue.status === 'released' && !open) action('revise', 'Check out & create revision');
    if (can('cancel') && issue.author === role() && issue.previous_id && ['in_preparation', 'in_review'].includes(issue.status)) action('cancel', 'Cancel revision');
    if (!actions.children.length) element('p', 'No available actions for this identity and issue state. Sign in with an authorized account if review or release is required.', box, 'muted');
}

async function detail(parent, doc) {
    button(parent, '← All documents', async () => { selectedDocument = null; selectedIssue = null; await render(); });
    element('h1', doc.title, parent);
    element('p', `${doc.number} · ${doc.author}`, parent, 'muted');
    const issues = await api(`documents/${doc.id}/issues`);
    const issue = issues.find((item) => item.id === selectedIssue) ?? issues.find((item) => item.id === doc.current_issue) ?? issues.at(-1);
    if (!issue) return;
    selectedIssue = issue.id;
    const files = await api(`issues/${issue.id}/files`);
    metrics(parent, [['Selected revision', revisionLabel(issue.revision)], ['Phase', label(issue.phase)], ['Status', label(issue.status)], ['Revision flag', label(issue.flag)], ['Released revision', revisionLabel(issues.find((item) => item.id === doc.current_issue)?.revision ?? 0) || 'None']]);
    const lifecycle=element('div',undefined,parent,'lifecycle');
    const stages=[['creation','Creation'],['revision','Revision'],['approval','Approval'],['release','Release'],['storage_active','Active storage'],['archiving','Historic archive']];
    for(const [key,name] of stages){if(key==='creation'&&issue.previous_id||key==='revision'&&!issue.previous_id)continue;const step=element('span',name,lifecycle,'lifecycle-step');if(key===issue.phase){step.classList.add('current');step.setAttribute('aria-current','step');}}
    const tabs = element('div', undefined, parent, 'actions');
    for (const name of ['Overview', 'Revisions', 'Files', 'Records', 'Activity']) button(tabs, name, async () => { tab = name; await render(); }, tab === name);
    if (tab === 'Overview') {
        metrics(panel(parent, 'Document information'), [['Document ID', doc.id.slice(0,8)+'…'], ['Document number', doc.number], ['Author', doc.author], ['Created at', new Date(doc.created_at).toLocaleString()], ['Selected issue', 'Revision '+revisionLabel(issue.revision)], ['Previous issue', issue.previous_id ? 'Revision '+revisionLabel(issues.find(x=>x.id===issue.previous_id)?.revision || 0) : '—']]);
        await workflow(parent, doc, issue, files, issues);
        uploadForm(parent, issue);
        fileTable(panel(parent, 'Selected issue files'), files, issue);
    } else if (tab === 'Revisions') {
        table(panel(parent, 'Revision history'), ['Revision', 'Phase', 'Status', 'Flag', ''], issues.map((item) => [revisionLabel(item.revision), label(item.phase), label(item.status), label(item.flag), (cell) => button(cell, 'Open revision', async () => { selectedIssue = item.id; tab = 'Overview'; await render(); })]));
    } else if (tab === 'Files') {
        uploadForm(parent, issue);
        fileTable(panel(parent, 'Files'), files, issue);
    } else if (tab === 'Records') {
        const box=panel(parent,'Document records');
        const records=await api(`issues/${issue.id}/records`);
        const recordsTable=table(box,['Type','Details','Actor','Time'],records.map(r=>[label(r.kind),cell=>{const f=files.find(f=>r.details.startsWith(f.id+':'));let summary=r.details;if(f){summary=f.name+' — '+r.details.slice(f.id.length+2);if(r.kind==='signature_metadata'){try{const m=JSON.parse(r.details.slice(f.id.length+2));summary=f.name+' — '+[m.party,m.organization,m.signatory,m.medium].filter(Boolean).join(' · ');}catch{}}}element('span',summary,cell);if(f||r.details.length>160){const d=element('details',undefined,cell);element('summary','View details',d);if(r.kind==='signature_metadata'&&f){try{const m=JSON.parse(r.details.slice(f.id.length+2));const grid=element('div',undefined,d,'signature-grid');for(const [k,t] of Object.entries({party:'Approval party',organization:'Organization',signatory:'Signatory',date:'Approval date',medium:'Medium',location:'Physical location'})){if(!m[k])continue;const item=element('div',undefined,grid);element('small',t,item);element('div',m[k],item);} }catch{element('p',r.details,d);}}else element('p',f?r.details.slice(f.id.length+2):r.details,d);if(f){element('small','File ID: '+f.id,d,'muted');}}},r.actor,new Date(r.created_at).toLocaleString()]));box.classList.add('records-panel');
        const kinds=[];
        if(can('edit')&&issue.author===role()&&issue.previous_id&&issue.status==='in_preparation') kinds.push('revision_notice');
        if(can('approve')) kinds.push('protection_notice'); if(can('create_archive_master')) kinds.push('archive_master_plan'); if(can('prepare_migration')) kinds.push('migration_plan');
        if(kinds.length){const select=element('select',undefined,box);for(const k of kinds){const o=element('option',label(k),select);o.value=k;}const details=element('textarea',undefined,box);details.placeholder='Describe evidence, purpose, change or retention plan';button(box,'Add record',async()=>{await api(`issues/${issue.id}/records`,'POST',{kind:select.value,details:details.value});await render();message('Record saved');});}
        element('p','Preservation evidence requires human assessment; signature files are not cryptographically verified.',box,'muted');
        if(!kinds.length) element('p','Read-only: no record creation permission.',box,'muted');
        element("p","Use the dedicated management pages to prepare or verify evidence.",box,"muted");

    } else {
        const ids = new Set([doc.id, ...issues.map((item) => item.id), ...files.map((file) => file.id)]);
        await auditTable(parent, ids);
    }
}

async function preservationPanels(parent,issue,files,records,archiveOnly=false){
    for(const [kind,title,permission] of [['archive_master','Archive Master','create_archive_master'],['signature','Signature Document','upload_signature'],['migration_candidate','Original Migration','prepare_migration']]){
        if(archiveOnly && kind!==(archiveOnly===true?'archive_master':archiveOnly))continue;
        const box=panel(parent,title);
        const matching=files.filter(f=>f.role===kind);
        fileTable(box,matching,issue);
        if(kind==='migration_candidate'){
            for(const f of matching)element('p',f.name+' · '+label(f.migration_state||'pending'),box,'muted');
            const history=records.filter(r=>r.kind==='original_transfer');
            if(history.length){element('h3','Migration history',box);table(box,['Former original','New original','Assessment','Authorized by','Time'],history.map(r=>{const m=r.details.match(/^(.+?) -> (.+?); candidate (.+)$/);const name=id=>files.find(f=>f.id===id)?.name||id;const assessment=m&&records.find(x=>x.kind==='migration_candidate'&&x.details.startsWith(m[3]+':'));return [m?name(m[1]):r.details,m?name(m[2]):'—',assessment?assessment.details.slice(m[3].length+2):'—',r.actor,new Date(r.created_at).toLocaleString()];}));}
            const originals=files.filter(f=>['original','former_original'].includes(f.role));if(originals.length){element('h3','Controlled originals',box);fileTable(box,originals,issue);}
        }
        const retentionRows=kind==='archive_master'?await api(`issues/${issue.id}/retention`):[];if(kind==='archive_master'&&!matching.length){for(const r of records.filter(r=>r.kind==='archive_manual_required'))element('p','Manual required: '+r.details,box);}
        if(kind==='signature')for(const f of matching){
            const decisions=records.filter(r=>['signature_verified','signature_rejected'].includes(r.kind)&&r.details.startsWith(f.id+':'));
            const state=decisions.at(-1)?.kind||'pending';element('h3',f.name,box);element('p',state==='signature_verified'?'Human verified — signature evidence':label(state),box,'signature-state');element('p','Cryptographic signature verification: not implemented. Human assessment does not validate certificates or digital signatures.',box,'muted');
            const meta=records.find(r=>r.kind==='signature_metadata'&&r.details.startsWith(f.id+': '));if(meta){try{const m=JSON.parse(meta.details.slice(f.id.length+2));const grid=element('div',undefined,box,'signature-grid');for(const [k,t] of [['party','Approval party'],['organization','Organization'],['signatory','Signatory'],['date','Approval date'],['medium','Signature medium'],['location','Physical location']]){if(k==='location'&&m.medium!=='paper')continue;const item=element('div',undefined,grid);element('small',t,item);element('div',m[k]||'—',item);}}catch{element('p','Legacy metadata unavailable',box,'muted');}}
            if(can('verify_signature')&&issue.status==='approved'&&state==='pending'){
                const checks=['Correct document and revision','Technical content matches original','Required signature or stamp present','Signatory identity and authority confirmed','Approval conditions satisfied'].map(t=>{const l=element('label',undefined,box,'checkline');const x=element('input',undefined,l);x.type='checkbox';l.append(t);return x;});
                const note=element('textarea',undefined,box);note.placeholder='Verification findings or rejection reason';
                const actions=element('div',undefined,box,'actions');const verify=button(actions,'Verify signature evidence',async()=>{await api(`files/${f.id}/verify-signature`,'POST',{assessment:note.value,checks:checks.map(x=>x.checked),decision:'verify'});await render();});const reject=button(actions,'Reject signature evidence',async()=>{await api(`files/${f.id}/verify-signature`,'POST',{assessment:note.value,decision:'reject'});await render();});const update=()=>{verify.disabled=!checks.every(x=>x.checked)||!note.value.trim();reject.disabled=!note.value.trim();};checks.forEach(x=>x.onchange=update);note.oninput=update;update();
            }
        }
        if(kind==='archive_master')for(const f of matching){
            const done=records.some(r=>r.kind==='archive_verified'&&r.details.startsWith(f.id+':')); const rejected=records.some(r=>r.kind==='archive_rejected'&&r.details.startsWith(f.id+':'));
            const info=element('div',undefined,box,'evidence-form');element('h3',f.name,info);element('p',(rejected?'Rejected — not an accepted Archive Master':done?'Human verified':'Pending verification')+' · Source: '+(files.find(x=>x.id===f.source_id)?.name||f.source_id),info);element('p','Independent PDF/A / format conformance: not validated',info,'muted');for(const r of retentionRows.filter(r=>r.file_id===f.id))element('p',`Retention: ${r.retain_until} · ${label(r.state)}`,info);const assessment=records.find(r=>r.kind==='archive_master'&&r.details.startsWith(f.id+':'));const decisionRecord=records.filter(r=>['archive_verified','archive_rejected'].includes(r.kind)&&r.details.startsWith(f.id+':')).at(-1);if(decisionRecord)element('p','Assessment: '+decisionRecord.details.slice(f.id.length+2),info);else if(assessment)element('p',assessment.details.slice(f.id.length+2),info,'muted');
            if(!done&&!rejected&&can('verify_archive_master')){const note=element('textarea',undefined,box);note.placeholder='Confirm format suitability, retrieval, reproduction and retained information';const actions=element('div',undefined,box,'actions');for(const decision of ['verify','reject'])button(actions,decision==='verify'?'Verify archive master':'Reject candidate',async()=>{await api(`files/${f.id}/verify-archive`,'POST',{assessment:note.value,decision});await render();});}
        }
        if(!can(permission)||!['approved','released','replaced'].includes(issue.status)){element('p','Read-only or issue not approved.',box,'muted');continue;}
        if(kind==='signature'&&issue.status!=='approved'){element('p','Released evidence is read-only.',box,'muted');continue;}
        const live=matching.filter(f=>!records.some(r=>r.kind==='archive_rejected'&&r.details.startsWith(f.id+':')));
        if(kind==='archive_master'&&live.length&&!can('verify_archive_master'))continue;
        const alternative=kind==='archive_master'&&live.length>0;
        const form=element('div',undefined,box,'evidence-form');form.hidden=true;const opener=button(box,kind==='signature'?'Add signature evidence':kind==='archive_master'?(alternative?'Add alternative preservation format':'Prepare archive master'):'Prepare migration',async()=>{form.hidden=false;opener.hidden=true;});
        const method=element('select',undefined,form);for(const m of kind==='archive_master'&&!alternative?['internal_copy','pdfa','manual']:['manual']){const o=element('option',label(m),method);o.value=m;}
        if(kind==='signature')method.hidden=true;const input=element('input',undefined,form);input.type='file';input.hidden=method.value!=='manual';method.onchange=()=>{input.hidden=method.value!=='manual';fidelity.disabled=method.value!=='manual';};
        const assessment=element('textarea',undefined,form);assessment.placeholder=kind==='signature'?'Additional approval notes (optional)':'Purpose, format, assessment and information loss';
        const meta={}, errors={};if(kind==='signature'){const grid=element('div',undefined,form,'signature-grid');for(const [key,title,options] of [['party','Approval party',['customer','authority']],['organization','Organization'],['signatory','Signatory'],['date','Approval date'],['medium','Signature medium',['electronic','paper']],['location','Physical storage location']]){const field=element('div',undefined,grid);const l=element('label',title+' *',field,'fieldlabel');const x=element(options?'select':'input',undefined,field);x.id='signature-'+key;l.htmlFor=x.id;if(options)for(const v of options){const o=element('option',v,x);o.value=v;}else if(key==='date'){x.type='date';const d=new Date();x.value=new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,10);}meta[key]=x;errors[key]=element('small','',field,'error');}const toggle=()=>{meta.location.parentElement.hidden=meta.medium.value!=='paper';if(meta.medium.value!=='paper'){meta.location.value='';errors.location.textContent='';}};meta.medium.onchange=toggle;toggle();}
        const fileError=element('p','',form,'error');const formError=element('p','',form,'error');
        const retention=element('input',undefined,form);retention.type='date';retention.value='';retention.title='Retain until';retention.hidden=kind!=='archive_master';
        const fidelity=element('select',undefined,form);for(const v of ['clone','equivalent','essential']){const o=element('option',v,fidelity);o.value=v;}fidelity.hidden=kind!=='archive_master';fidelity.disabled=method.value!=='manual';
        const actions=element('div',undefined,form,'actions');button(actions,'Cancel',async()=>{form.hidden=true;opener.hidden=false;});button(actions,'Store '+title,async()=>{fileError.textContent='';formError.textContent='';if(kind==='signature'){let valid=true;for(const [k,x] of Object.entries(meta)){const missing=(k!=='location'||meta.medium.value==='paper')&&!x.value.trim();errors[k].textContent=missing?'Required field':'';x.setAttribute('aria-invalid',String(missing));if(missing)valid=false;}if(!input.files[0]){fileError.textContent='Choose a signed file';valid=false;}if(!valid)return;}try{let content='',name='Internal copy';if(method.value==='manual'){const f=input.files[0];if(!f||f.size>10485760)throw Error('Choose file up to 10 MiB');name=f.name;content=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(f);});}await api(`issues/${issue.id}/preservation`,'POST',{kind,name,content,alternative,assessment:assessment.value||(kind==='signature'?'Additional approval evidence':''),signature_metadata:kind==='signature'?Object.fromEntries(Object.entries(meta).map(([k,v])=>[k,v.value])):null,method:method.value,retention:retention.value||'Company policy',fidelity:method.value==='internal_copy'?'clone':method.value==='pdfa'?'equivalent':fidelity.value});await render();message('Evidence stored');}catch(e){formError.textContent=e.message;}});
    }
}

async function auditTable(parent, ids = null) {
    const logs = await api('audit');
    const box=panel(parent,'Audit trail');const search=element('input',undefined,box);search.placeholder='Filter actor, action, target or date';const results=element('div',undefined,box);function draw(){results.replaceChildren();const q=search.value.toLowerCase();table(results,['Local time','Actor','Action','Target'],logs.filter(l=>(!ids||ids.has(l.target))&&Object.values(l).join(' ').toLowerCase().includes(q)).map(l=>[new Date(l.created_at).toLocaleString(),l.actor,label(l.action),cell=>{element('span',l.target_label||l.target,cell,'audit-target');if(l.target_detail)element('div',l.target_detail,cell,'muted');if(l.target_label!==l.target){const d=element('details',undefined,cell);element('summary','Technical details',d);element('small',l.target,d);button(d,'Copy ID',async()=>navigator.clipboard.writeText(l.target));}}]));}search.oninput=draw;draw();
}

async function render() {
    renderNav();
    const parent = $('view');
    parent.replaceChildren();
    document.querySelector('main').scrollTop=0;
    if (page === 'Administration') return administration(parent);
    const docs = await api('documents');
    if (page === 'Documents' && selectedDocument) {
        const doc = docs.find((item) => item.id === selectedDocument);
        if (doc) return detail(parent, doc);
    }
    element('h1', page, parent);
    if (page === 'Audit Logs') return auditTable(parent);
    if (page === 'Documents') {
        createForm(parent);
        const box=panel(parent,'Document register');const search=element('input',undefined,box);search.placeholder='Search number, title or author';const sort=element('select',undefined,box);sort.setAttribute('aria-label','Sort documents');for(const [key,name] of [['number','Document number'],['title','Title'],['author','Author']]){const o=element('option',name,sort);o.value=key;}const results=element('div',undefined,box);function draw(){results.replaceChildren();const q=search.value.toLowerCase();table(results,['Number','Title','Author',''],docs.filter(d=>[d.number,d.title,d.author].some(v=>v.toLowerCase().includes(q))).sort((a,b)=>a[sort.value].localeCompare(b[sort.value])).map(doc=>[doc.number,doc.title,doc.author,cell=>button(cell,'Open document',()=>openDocument(doc.id))]));}search.oninput=draw;sort.onchange=draw;draw();
        return;
    }
    const entries = [];
    for (const doc of docs) {
        for (const issue of await api(`documents/${doc.id}/issues`)) entries.push({ doc, issue });
    }
    if (page === 'Dashboard') { element('p','Document control · lifecycle and preservation overview',parent,'muted'); metrics(parent, [['Documents', docs.length], ['Released issues', entries.filter(({ issue }) => issue.status === 'released').length], ['In review', entries.filter(({ issue }) => issue.status === 'in_review').length], ['Archived', entries.filter(({ issue }) => issue.phase === 'archiving').length], ['Open revisions', entries.filter(({issue})=>issue.previous_id&&['in_preparation','in_review','approved'].includes(issue.status)).length]]); const recent=panel(parent,'Recent activity');const logs=await api('audit');table(recent,['Local time','Actor','Action','Target'],logs.slice(0,6).map(l=>[new Date(l.created_at).toLocaleString(),l.actor,label(l.action),l.target_label||l.target])); }
    if(['Archive Master Management','Signature Management','Original Migration'].includes(page)){
        const kind=({'Archive Master Management':'archive_master','Signature Management':'signature','Original Migration':'migration_candidate'})[page];
        const eligible=entries.filter(e=>['approved','released','replaced'].includes(e.issue.status));
        const chosen=eligible.find(e=>e.issue.id===selectedIssue);
        if(chosen){const {doc,issue}=chosen;button(parent,'← All documents',async()=>{selectedIssue=null;document.querySelector('main').scrollTop=0;await render();});element('h2',doc.number+' · '+doc.title+' · Revision '+revisionLabel(issue.revision),parent);await preservationPanels(parent,issue,await api(`issues/${issue.id}/files`),await api(`issues/${issue.id}/records`),kind);return;}
        const box=panel(parent,'Document register');const search=element('input',undefined,box);search.placeholder='Search number, title or revision';const results=element('div',undefined,box);
        const rows=await Promise.all(eligible.map(async({doc,issue})=>{const files=await api(`issues/${issue.id}/files`),records=await api(`issues/${issue.id}/records`);const matching=files.filter(f=>f.role===kind);let status='Not started';if(kind==='signature'){const states=matching.map(f=>records.filter(r=>['signature_verified','signature_rejected'].includes(r.kind)&&r.details.startsWith(f.id+':')).at(-1)?.kind||'pending');status=states.includes('pending')?'Pending verification':states.includes('signature_verified')?'Verified':states.includes('signature_rejected')?'Rejected':records.filter(r=>r.kind==='signature_policy').at(-1)?.details==='required'?'Awaiting evidence':'Not required';}else if(kind==='archive_master'){const states=matching.map(f=>records.some(r=>r.kind==='archive_rejected'&&r.details.startsWith(f.id+':'))?'Rejected':records.some(r=>r.kind==='archive_verified'&&r.details.startsWith(f.id+':'))?'Verified':'Pending verification');status=matching.length?(states.includes('Verified')?'Verified':states.includes('Pending verification')?'Pending verification':'Rejected'):records.some(r=>r.kind==='archive_manual_required')?'Manual required':'Not started';}else{status=matching.some(f=>f.migration_state==='pending')?'Pending transfer':records.some(r=>r.kind==='original_transfer')?'Migrated':'No migration';}return {doc,issue,status};}));
        function draw(){results.replaceChildren();const q=search.value.toLowerCase();table(results,['Document','Title','Revision','Status',''],rows.filter(({doc,issue,status})=>[doc.number,doc.title,revisionLabel(issue.revision),status].join(' ').toLowerCase().includes(q)).map(({doc,issue,status})=>[doc.number,doc.title,revisionLabel(issue.revision),status,cell=>button(cell,'Open',async()=>{selectedIssue=issue.id;document.querySelector('main').scrollTop=0;await render();})]));}search.oninput=draw;draw();return;
    }
    if (page === 'Controlled Vault') {
        const box = panel(parent, 'Protected originals');
        element('p', 'Approved originals are stored as read-only filesystem snapshots. Downloads verify SHA-256 integrity.', box);
        for (const { doc, issue } of entries) {
            const files = (await api(`issues/${issue.id}/files`)).filter((file) => file.role === 'original');
            if (files.length) { element('h3', `${doc.number} · Revision ${revisionLabel(issue.revision)}`, box); fileTable(box, files, issue); }
        }
        return;
    }
    const filtered = entries.filter(({ issue }) => {
        if (page === 'My Workspace') return issue.author === role() && issue.status === 'in_preparation';
        if (page === 'Active Storage') return issue.phase === 'storage_active';
        if (page === 'Historic Archive') return issue.phase === 'archiving';
        if (page === 'Revision Management') return issue.previous_id || issue.status === 'released';
        return true;
    });
    table(panel(parent, 'Issues'), ['Document', 'Revision', 'Phase', 'Status', ''], filtered.map(({ doc, issue }) => [doc.number, revisionLabel(issue.revision), label(issue.phase), label(issue.status), (cell) => button(cell, 'Open document', () => openDocument(doc.id, issue.id))]));
}

let adminTab = "Users";
async function administration(parent) {
    element('h1','Administration',parent);
    const catalog=await api('admin/catalog');
    const tabs=[...(can('manage_users')?['Users']:[]),...(can('manage_roles')?['Roles']:[])];
    if(!tabs.includes(adminTab)) adminTab=tabs[0];
    const bar=element('div',undefined,parent,'actions');
    for(const name of tabs) button(bar,name,async()=>{adminTab=name;await render();},adminTab===name);
    const groups={'Documents':['read','create','edit'],'Lifecycle':['submit','approve','reject','release','revise','cancel'],'Vault':['replica'],'Preservation':['create_archive_master','verify_archive_master','upload_signature','verify_signature','prepare_migration','authorize_migration','restricted_access','download_archive_master','download_signature'],'Administration':['manage_users','manage_roles']};
    function roleSelect(parent, value) {
        const select=element('select',undefined,parent);
        for(const r of catalog.roles) {const option=element('option',r,select);option.value=r;}
        if(value) select.value=value;
        return select;
    }
    if (adminTab==='Users') {
        const box=panel(parent,'Users');
        table(box,['Username','Status','Role','Actions'],(await api('admin/users')).map(u=>[u.username,u.active?'Active':'Inactive',u.role,cell=>button(cell,'Edit',async()=>{
            box.querySelector('.user-editor')?.remove();const editor=panel(box,'Edit '+u.username);editor.classList.add('user-editor');const access=await api('admin/users/'+encodeURIComponent(u.username)+'/access');element('h3','Effective permissions',editor);element('p','Inherited from '+access.role+': '+access.permissions.map(label).join(' · '),editor,'muted');
            const role=roleSelect(editor,u.role);
            const active=element('input',undefined,editor);active.type='checkbox';active.checked=Boolean(u.active);element('span',' Active account ',editor);
            const password=element('input',undefined,editor);password.type='password';password.placeholder='New password (optional)';
            button(editor,'Save user',async()=>{await api('admin/users/'+encodeURIComponent(u.username),'PUT',{role:role.value,active:active.checked,password:password.value||null});await render();message('User updated');});
            button(editor,'Cancel',async()=>editor.remove());
        })]));
        const username=element('input',undefined,box); username.placeholder='Username';
        const password=element('input',undefined,box); password.type='password'; password.placeholder='Password (12+ characters)';
        const role=roleSelect(box);
        button(box,'Create user',async()=>{await api('admin/users','POST',{username:username.value,password:password.value,role:role.value});await render();message('User created');});
    }
    if (adminTab==='Roles') {
        const box=panel(parent,'Role management');
        const assigned=await api('admin/roles');
        const select=roleSelect(box);
        const fields=element('div',undefined,box,'permission-grid');
        let checks={};
        function draw(initial){fields.replaceChildren();checks={};for(const [title,items] of Object.entries(groups)){
            const group=element('div',undefined,fields,'permission-group');element('h3',title,group);
            for(const p of items){const row=element('label',undefined,group);const input=element('input',undefined,row);input.type='checkbox';input.checked=initial.includes(p);element('span',label(p),row);checks[p]=input;}
        }}
        const current=()=>assigned.filter(r=>r.role===select.value).map(r=>r.permission);
        const chosen=()=>Object.keys(checks).filter(p=>checks[p].checked);
        select.onchange=()=>draw(current());draw(current());
        const actions=element('div',undefined,box,'actions');
        button(actions,'Save permissions',async()=>{if(!await confirmDialog('Update permissions for all users assigned to '+select.value+'?'))return;await api('admin/roles/'+encodeURIComponent(select.value),'PUT',{permissions:chosen()});session.permissions=(await api('me')).permissions;await render();message('Permissions saved');});
        button(actions,'Discard changes',async()=>draw(current()));
        button(actions,'Delete role',async()=>{if(!await confirmDialog('Delete unused role '+select.value+'?'))return;await api('admin/roles/'+encodeURIComponent(select.value),'DELETE');await render();message('Role deleted');});
        const create=panel(parent,'Create new role');
        const name=element('input',undefined,create);name.placeholder='New role name';
        element('p','Select initial permissions below. At least one is required.',create,'muted');
        const grid=element('div',undefined,create,'permission-grid');const initial={};
        for(const [title,items] of Object.entries(groups)){const group=element('div',undefined,grid,'permission-group');element('h3',title,group);for(const p of items){const row=element('label',undefined,group);const input=element('input',undefined,row);input.type='checkbox';initial[p]=input;element('span',label(p),row);}}
        button(create,'Create role',async()=>{await api('admin/role-definitions','POST',{role:name.value.trim(),permissions:Object.keys(initial).filter(p=>initial[p].checked)});await render();message('Role created');});
    }
}
function showLogin() {
    session=null; $('application').hidden=true; $('logout').hidden=true; $('identity').textContent='';
    const box=$('login'); box.hidden=false; box.replaceChildren();
    const form=element('form',undefined,box); element('h1','Sign in to TDMS',form);
    const username=element('input',undefined,form); username.placeholder='Username'; username.autocomplete='username'; username.required=true;
    const password=element('input',undefined,form); password.type='password'; password.placeholder='Password'; password.autocomplete='current-password'; password.required=true;
    const submit=element('button','Sign in',form); submit.type='submit'; const error=element('p','',form);
    form.onsubmit=async(e)=>{e.preventDefault();submit.disabled=true;try {session=await api('login','POST',{username:username.value,password:password.value});box.hidden=true;$('application').hidden=false;$('logout').hidden=false;$('identity').textContent=role();page='Dashboard';selectedDocument=null;selectedIssue=null;await render();}catch(e){error.textContent=e.message;}finally{submit.disabled=false;}};
}
$('logout').onclick=async()=>{try{await api('logout','POST');}finally{showLogin();}};
showLogin();

function confirmDialog(text){return new Promise(resolve=>{const d=element('dialog',undefined,document.body,'confirm-dialog');element('h2','Confirm action',d);element('p',text,d);const a=element('div',undefined,d,'actions');const finish=v=>{d.close();d.remove();resolve(v);};element('button','Cancel',a).onclick=()=>finish(false);element('button','Confirm',a).onclick=()=>finish(true);d.oncancel=e=>{e.preventDefault();finish(false);};d.showModal();});}
