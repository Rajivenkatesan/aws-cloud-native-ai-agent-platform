import {useState} from 'react';
const API = import.meta.env.VITE_API_BASE_URL || '';
export default function App(){
 const [messages,setMessages]=useState([{role:'assistant',text:'Welcome! Ask a question to start.'}]);
 const [input,setInput]=useState(''),[busy,setBusy]=useState(false),[file,setFile]=useState(null),[status,setStatus]=useState('');
 async function send(e){e.preventDefault();const message=input.trim();if(!message||busy)return;setMessages(m=>[...m,{role:'user',text:message}]);setInput('');setBusy(true);
 try{const r=await fetch(`${API}/api/chat`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});const d=await r.json();if(!r.ok)throw Error(d.detail||'Request failed');setMessages(m=>[...m,{role:'assistant',text:d.answer}]);}
 catch(err){setMessages(m=>[...m,{role:'assistant',text:`Error: ${err.message}`}]);}finally{setBusy(false)}}
 async function upload(e){e.preventDefault();if(!file)return;const data=new FormData();data.append('file',file);setStatus('Uploading...');try{const r=await fetch(`${API}/api/documents`,{method:'POST',body:data});const d=await r.json();if(!r.ok)throw Error(d.detail||'Upload failed');setStatus(`Uploaded: ${d.key}`)}catch(err){setStatus(err.message)}}
 return <main><header><h1>Cloud AI Agent Platform</h1><p>AWS · Bedrock · Kubernetes</p></header><section><article><h2>AI Assistant</h2><div className="messages">{messages.map((m,i)=><div className={m.role} key={i}><b>{m.role.toUpperCase()}</b><p>{m.text}</p></div>)}{busy&&<p>Thinking...</p>}</div><form onSubmit={send}><input value={input} onChange={e=>setInput(e.target.value)} placeholder="Ask something..."/><button disabled={busy||!input.trim()}>Send</button></form></article><aside><h2>Document knowledge base</h2><p>Upload a .txt file to S3.</p><form onSubmit={upload}><input type="file" accept=".txt" onChange={e=>setFile(e.target.files?.[0]||null)}/><button disabled={!file}>Upload</button></form><p>{status}</p><small>Starter RAG uses lexical retrieval, not vector search.</small></aside></section></main>
}
