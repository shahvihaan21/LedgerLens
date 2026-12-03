const form=document.querySelector("#upload-form");
const input=document.querySelector("#file-input");
const label=document.querySelector("#file-label");
const dropzone=document.querySelector("#dropzone");
const button=document.querySelector("#submit");
const statusNode=document.querySelector("#status");
const results=document.querySelector("#reportDetails");
const money=value=>new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:2}).format(Number(value||0));
let importedRows=[];
input.addEventListener("change",()=>{label.textContent=input.files[0]?.name||"Drop a statement here"});
["dragenter","dragover"].forEach(type=>dropzone.addEventListener(type,event=>{event.preventDefault();dropzone.classList.add("drag")}));
["dragleave","drop"].forEach(type=>dropzone.addEventListener(type,event=>{event.preventDefault();dropzone.classList.remove("drag")}));
dropzone.addEventListener("drop",event=>{if(event.dataTransfer.files.length){input.files=event.dataTransfer.files;label.textContent=input.files[0].name}});
form.addEventListener("submit",async event=>{
 event.preventDefault();if(!input.files.length)return;
 button.disabled=true;statusNode.textContent="Reading and validating the statement…";
 try{
  const response=await fetch("/api/import",{method:"POST",body:new FormData(form)});
  const payload=await response.json();
  if(!response.ok)throw new Error(payload.error||"Import failed");
  importedRows=payload.transactions||[];render(payload);
  statusNode.textContent=payload.filename+" processed. Review the report and compare it with the original statement.";
 }catch(error){statusNode.textContent=error.message;document.querySelector("#reportState").textContent="IMPORT FAILED"}
 finally{button.disabled=false}
});
function render(data){
 const v=data.validation;
 document.querySelector("#validMetric").textContent=v.valid_records;
 document.querySelector("#validFoot").textContent=(data.format||"Statement")+" · valid extracted rows";
 document.querySelector("#debitMetric").textContent=money(v.debit_total);
 document.querySelector("#debitFoot").textContent=v.debit_count+" debit transactions";
 document.querySelector("#creditMetric").textContent=money(v.credit_total);
 document.querySelector("#creditFoot").textContent=v.credit_count+" credit transactions";
 document.querySelector("#reviewMetric").textContent=Number(v.invalid_records||0)+Number(v.duplicate_records||0);
 document.querySelector("#reviewFoot").textContent=v.invalid_records+" invalid · "+v.duplicate_records+" duplicates";
 document.querySelector("#reportState").textContent="REPORT READY";
 document.querySelector("#reportState").classList.add("ready");
 document.querySelector("#reportPlaceholder").hidden=true;
 results.hidden=false;
 const warnings=[...(v.warnings||[]),...(v.unresolved_errors||[]).map(x=>(x.location||"Record")+": "+x.message)];
 document.querySelector("#warnings").innerHTML=warnings.length?warnings.map(x=>'<div class="warning">'+escapeHtml(x)+'</div>').join(""):'<p class="muted">No extraction warnings reported.</p>';
 const recon=v.statement_reconciliation;
 const reconNode=document.querySelector("#reconciliation");
 if(recon){reconNode.hidden=false;reconNode.innerHTML='<strong>Statement reconciliation: '+escapeHtml(recon.status)+'</strong><br>'+escapeHtml(recon.note||"")+(recon.checks||[]).map(c=>'<p>'+escapeHtml(c.field)+': statement '+escapeHtml(c.printed)+' · extracted '+escapeHtml(c.extracted)+' · '+(c.matches?'match':'difference')+'</p>').join("")}
 else reconNode.hidden=true;
 document.querySelector("#transactionCount").textContent=importedRows.length+" RECORDS";
 renderRows(importedRows);
}
function renderRows(rows){
 const body=document.querySelector("#transactions");
 if(!rows.length){body.innerHTML='<tr><td colspan="5" class="empty-row">No valid transactions were extracted.</td></tr>';return}
 body.innerHTML=rows.map(tx=>'<tr><td>'+escapeHtml(tx.transaction_date)+(tx.transaction_time?' · '+escapeHtml(tx.transaction_time.slice(0,5)):'')+'</td><td>'+escapeHtml(tx.description)+'</td><td>'+escapeHtml(tx.category||"Uncategorised")+'</td><td><span class="direction '+escapeHtml(tx.direction)+'">'+escapeHtml(tx.direction)+'</span></td><td class="amount">'+(tx.direction==="debit"?'− ':'+ ')+money(tx.amount)+'</td></tr>').join("");
}
document.querySelector("#transactionSearch").addEventListener("input",event=>{
 const q=event.target.value.trim().toLowerCase();
 renderRows(importedRows.filter(tx=>[tx.description,tx.category,tx.direction,tx.transaction_date].join(" ").toLowerCase().includes(q)));
});
document.querySelectorAll(".nav-item[data-section]").forEach(item=>item.addEventListener("click",()=>{
 document.querySelectorAll(".nav-item").forEach(nav=>nav.classList.remove("active"));item.classList.add("active");
}));
function escapeHtml(value){return String(value??"").replace(/[&<>"']/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]))}
