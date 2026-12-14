import {useEffect, useState} from 'react';
import api from './api';

const groups = ['A+','A-','B+','B-','AB+','AB-','O+','O-'];
const initialDonorForm = {
  username:'', email:'', password:'', full_name:'', phone:'',
  blood_group:'O+', city:'', area:'', consent_to_contact:true,
};
const initialRequestForm = {
  patient_name:'', blood_group:'O+', component:'Whole Blood', units_needed:1,
  hospital_name:'', hospital_phone:'', city:'', area:'', needed_by:'',
  urgency:'CRITICAL', details:'',
};

export default function App(){
  const [stats,setStats]=useState({});
  const [message,setMessage]=useState('');
  const [openRequests,setOpenRequests]=useState([]);
  const [responses,setResponses]=useState([]);
  const [donorProfile,setDonorProfile]=useState(()=>JSON.parse(localStorage.getItem('donorProfile')||'null'));
  const [donorMode,setDonorMode]=useState('register');
  const [donorForm,setDonorForm]=useState(initialDonorForm);
  const [loginForm,setLoginForm]=useState({username:'',password:''});
  const [requestForm,setRequestForm]=useState(initialRequestForm);
  const [filters,setFilters]=useState({blood_group:'',city:'',urgency:''});
  const [staffForm,setStaffForm]=useState({username:'',password:''});
  const [staffToken,setStaffToken]=useState(()=>localStorage.getItem('staffAccess'));
  const [adminData,setAdminData]=useState(null);

  async function load(){
    try{
      const [dashboard,requests]=await Promise.all([
        api.get('dashboard/'),
        api.get('open-requests/',{params:filters}),
      ]);
      setStats(dashboard.data);
      setOpenRequests(requests.data);
      if(donorProfile){
        const [profile,myResponses]=await Promise.all([
          api.get('donor-profile/'),
          api.get('my-responses/'),
        ]);
        setDonorProfile(profile.data);
        localStorage.setItem('donorProfile',JSON.stringify(profile.data));
        setResponses(myResponses.data);
      }
    }catch(e){
      setMessage('Could not load data. Check that the Django server is running.');
    }
  }

  useEffect(()=>{load();},[filters]);

  async function registerDonor(e){
    e.preventDefault();
    setMessage('');
    try{
      const response=await api.post('auth/donor-register/',donorForm);
      saveDonor(response.data);
      setMessage('Donor account connected. Matching requests are shown below.');
    }catch(err){setMessage(formatError(err,'Could not connect donor.')); }
  }

  async function loginDonor(e){
    e.preventDefault();
    setMessage('');
    try{
      const token=await api.post('auth/token/',loginForm);
      localStorage.setItem('access',token.data.access);
      localStorage.setItem('refresh',token.data.refresh);
      const profile=await api.get('donor-profile/');
      saveDonor({access:token.data.access,refresh:token.data.refresh,profile:profile.data});
      setMessage('Donor login successful.');
    }catch(err){setMessage(formatError(err,'Donor login failed.')); }
  }

  function saveDonor(data){
    localStorage.setItem('access',data.access);
    localStorage.setItem('refresh',data.refresh);
    localStorage.setItem('donorProfile',JSON.stringify(data.profile));
    setDonorProfile(data.profile);
  }

  function logoutDonor(){
    localStorage.removeItem('access');
    localStorage.removeItem('refresh');
    localStorage.removeItem('donorProfile');
    setDonorProfile(null);
    setResponses([]);
    setMessage('Donor logged out.');
  }

  async function respond(requestId,response){
    setMessage('');
    try{
      await api.post('respond/',{request_id:requestId,response});
      setMessage(response==='CAN_HELP'
        ?'Response sent. A licensed blood bank must verify eligibility and availability.'
        :'Response recorded as not available.');
      load();
    }catch(err){setMessage(formatError(err,'Could not send response.')); }
  }

  async function createRequest(e){
    e.preventDefault();
    setMessage('');
    try{
      await api.post('requests/',{
        ...requestForm,
        units_needed:Number(requestForm.units_needed),
        needed_by:new Date(requestForm.needed_by).toISOString(),
      });
      setMessage('Request created successfully. It is pending hospital/blood-bank verification.');
      setRequestForm(initialRequestForm);
      load();
    }catch(err){setMessage(formatError(err,'Could not create request.')); }
  }

  async function staffLogin(e){
    e.preventDefault();
    setMessage('');
    try{
      const token=await api.post('auth/token/',staffForm);
      localStorage.setItem('staffAccess',token.data.access);
      setStaffToken(token.data.access);
      setMessage('Staff login successful.');
    }catch(err){setMessage(formatError(err,'Staff login failed.')); }
  }

  async function loadAdmin(){
    if(!staffToken) return;
    try{
      const response=await api.get('admin-dashboard/',{
        headers:{Authorization:`Bearer ${staffToken}`},
      });
      setAdminData(response.data);
    }catch(err){setMessage(formatError(err,'Could not load admin dashboard.')); }
  }

  async function verifyRequest(id,status){
    try{
      await api.post(`requests/${id}/verify/`,{
        verification_status:status,
        verification_notes:'Reviewed from the BloodRescue AI dashboard.',
      },{headers:{Authorization:`Bearer ${staffToken}`}});
      setMessage(`Request ${id} marked ${status.toLowerLowerCase()}.`);
      loadAdmin();
    }catch(err){setMessage(formatError(err,'Could not verify request.')); }
  }

  useEffect(()=>{if(staffToken) loadAdmin();},[staffToken]);

  const matchingRequests=openRequests.filter(r=>donorProfile &&
    r.blood_group===donorProfile.blood_group &&
    r.city.toLowerCase().includes(donorProfile.city.toLowerCase())
  );

  return <main className="shell">
    <header>
      <div><p className="eyebrow">COMMUNITY EMERGENCY NETWORK</p><h1>BloodRescue <span>AI</span></h1><p className="sub">Connecting emergency requests with verified blood bank information.</p></div>
      <span className="pill">Public dashboard</span>
    </header>
    {message&&<div className="notice">{message}</div>}
    <section className="stats">
      <Stat label="Verified blood banks" value={stats.verified_blood_banks??'—'}/>
      <Stat label="Consenting available donors" value={stats.available_donors??'—'}/>
      <Stat label="Open requests" value={stats.open_requests??'—'}/>
      <Stat label="Confirmed inventory units" value={stats.inventory_units??'—'}/>
    </section>

    <div className="columns">
      <section className="panel">
        <h2>Create emergency request</h2>
        <p className="muted">Enter accurate hospital contact information.</p>
        <form onSubmit={createRequest}>
          <Field label="Patient name"><input required value={requestForm.patient_name} onChange={e=>setRequestForm({...requestForm,patient_name:e.target.value})}/></Field>
          <div className="two">
            <Field label="Blood group"><select value={requestForm.blood_group} onChange={e=>setRequestForm({...requestForm,blood_group:e.target.value})}>{groups.map(g=><option key={g}>{g}</option>)}</select></Field>
            <Field label="Units needed"><input type="number" min="1" max="10" required value={requestForm.units_needed} onChange={e=>setRequestForm({...requestForm,units_needed:e.target.value})}/></Field>
          </div>
          <Field label="Component"><select value={requestForm.component} onChange={e=>setRequestForm({...requestForm,component:e.target.value})}><option>Whole Blood</option><option>Red Blood Cells</option><option>Platelets</option><option>Plasma</option></select></Field>
          <Field label="Hospital name"><input required value={requestForm.hospital_name} onChange={e=>setRequestForm({...requestForm,hospital_name:e.target.value})}/></Field>
          <Field label="Hospital phone"><input required value={requestForm.hospital_phone} onChange={e=>setRequestForm({...requestForm,hospital_phone:e.target.value})}/></Field>
          <div className="two"><Field label="City"><input required value={requestForm.city} onChange={e=>setRequestForm({...requestForm,city:e.target.value})}/></Field><Field label="Area"><input value={requestForm.area} onChange={e=>setRequestForm({...requestForm,area:e.target.value})}/></Field></div>
          <Field label="Needed by"><input type="datetime-local" required value={requestForm.needed_by} onChange={e=>setRequestForm({...requestForm,needed_by:e.target.value})}/></Field>
          <Field label="Urgency"><select value={requestForm.urgency} onChange={e=>setRequestForm({...requestForm,urgency:e.target.value})}><option>CRITICAL</option><option>URGENT</option><option>NORMAL</option></select></Field>
          <Field label="Additional details"><textarea value={requestForm.details} onChange={e=>setRequestForm({...requestForm,details:e.target.value})}/></Field>
          <button type="submit">Submit request</button>
        </form>
      </section>

      <section className="panel">
        <h2>Request filters</h2>
        <p className="muted">Find open requests by blood group, city, or urgency.</p>
        <div className="two">
          <Field label="Blood group"><select value={filters.blood_group} onChange={e=>setFilters({...filters,blood_group:e.target.value})}><option value="">All groups</option>{groups.map(g=><option key={g}>{g}</option>)}</select></Field>
          <Field label="Urgency"><select value={filters.urgency} onChange={e=>setFilters({...filters,urgency:e.target.value})}><option value="">All urgency</option><option>CRITICAL</option><option>URGENT</option><option>NORMAL</option></select></Field>
        </div>
        <Field label="City"><input value={filters.city} onChange={e=>setFilters({...filters,city:e.target.value})}/></Field>
        <div className="request-list">
          {openRequests.map(r=><article className="request" key={r.id}>
            <div className="requesttop"><strong>{r.blood_group} · {r.units_needed} unit(s)</strong><span className="pill">{r.urgency}</span></div>
            <p>{r.component} · {r.city}{r.area?` · ${r.area}`:''}</p>
            <p className="muted small">Needed by: {new Date(r.needed_by).toLocaleString()}</p>
          </article>)}
          {openRequests.length===0&&<p className="empty">No requests match these filters.</p>}
        </div>
      </section>
    </div>

    <section className="panel donor-panel">
      <h2>{donorProfile?'Donor dashboard':'Connect as a donor'}</h2>
      {donorProfile?
        <div>
          <div className="donor-heading">
            <p className="muted">Welcome, {donorProfile.full_name}. {donorProfile.blood_group} · {donorProfile.city}</p>
            <button className="secondary" onClick={logoutDonor}>Logout</button>
          </div>
          <h3>Matching requests</h3>
          <div className="request-list">
            {matchingRequests.map(r=><article className="request" key={r.id}>
              <div className="requesttop"><strong>{r.blood_group} · {r.units_needed} unit(s)</strong><span className="pill">{r.urgency}</span></div>
              <p>{r.component} · {r.city}</p>
              <div className="actions"><button onClick={()=>respond(r.id,'CAN_HELP')}>I can help</button><button className="secondary" onClick={()=>respond(r.id,'NOT_AVAILABLE')}>Not available</button></div>
            </article>)}
            {matchingRequests.length===0&&<p className="empty">No matching open requests right now.</p>}
          </div>
          <h3>Your response status</h3>
          {responses.map(r=><div className="response-row" key={r.id}><span>Request #{r.request_id} · {r.blood_group} · {r.city}</span><span className="pill">{r.response}</span></div>)}
          {responses.length===0&&<p className="empty">You have not responded to a request yet.</p>}
        </div>
      :
        <div>
          <div className="tabs"><button className={donorMode==='register'?'active':''} onClick={()=>setDonorMode('register')}>Register</button><button className={donorMode==='login'?'active':''} onClick={()=>setDonorMode('login')}>Login</button></div>
          {donorMode==='register'?
            <form onSubmit={registerDonor}>
              <div className="two"><Field label="Username"><input required value={donorForm.username} onChange={e=>setDonorForm({...donorForm,username:e.target.value})}/></Field><Field label="Email"><input type="email" required value={donorForm.email} onChange={e=>setDonorForm({...donorForm,email:e.target.value})}/></Field></div>
              <Field label="Password"><input type="password" minLength="8" required value={donorForm.password} onChange={e=>setDonorForm({...donorForm,password:e.target.value})}/></Field>
              <Field label="Full name"><input required value={donorForm.full_name} onChange={e=>setDonorForm({...donorForm,full_name:e.target.value})}/></Field>
              <Field label="Phone"><input required value={donorForm.phone} onChange={e=>setDonorForm({...donorForm,phone:e.target.value})}/></Field>
              <div className="two"><Field label="Blood group"><select value={donorForm.blood_group} onChange={e=>setDonorForm({...donorForm,blood_group:e.target.value})}>{groups.map(g=><option key={g}>{g}</option>)}</select></Field><Field label="City"><input required value={donorForm.city} onChange={e=>setDonorForm({...donorForm,city:e.target.value})}/></Field></div>
              <Field label="Area"><input value={donorForm.area} onChange={e=>setDonorForm({...donorForm,area:e.target.value})}/></Field>
              <label className="consent"><input type="checkbox" checked={donorForm.consent_to_contact} onChange={e=>setDonorForm({...donorForm,consent_to_contact:e.target.checked})}/> I consent to a licensed blood bank contacting me.</label>
              <button type="submit">Connect as donor</button>
            </form>
          :
            <form onSubmit={loginDonor}>
              <Field label="Username"><input required value={loginForm.username} onChange={e=>setLoginForm({...loginForm,username:e.target.value})}/></Field>
              <Field label="Password"><input type="password" required value={loginForm.password} onChange={e=>setLoginForm({...loginForm,password:e.target.value})}/></Field>
              <button type="submit">Donor login</button>
            </form>
          }
        </div>
      }
    </section>

    <section className="panel admin-panel">
      <h2>Staff verification dashboard</h2>
      {!staffToken?
        <form onSubmit={staffLogin}>
          <Field label="Staff username"><input required value={staffForm.username} onChange={e=>setStaffForm({...staffForm,username:e.target.value})}/></Field>
          <Field label="Staff password"><input type="password" required value={staffForm.password} onChange={e=>setStaffForm({...staffForm,password:e.target.value})}/></Field>
          <button type="submit">Staff login</button>
        </form>
      :
        adminData&&<div>
          <div className="stats admin-stats">
            {Object.entries(adminData.counts).map(([label,value])=><Stat key={label} label={label.replaceAll('_',' ')} value={value}/>)}
          </div>
          <h3>Requests requiring review</h3>
          {adminData.requests.filter(r=>r.verification_status==='PENDING').map(r=><div className="admin-row" key={r.id}>
            <div><strong>#{r.id} · {r.blood_group} · {r.city}</strong><p className="muted small">{r.hospital_name} · {r.urgency}</p></div>
            <div className="actions"><button onClick={()=>verifyRequest(r.id,'VERIFIED')}>Verify</button><button className="secondary" onClick={()=>verifyRequest(r.id,'REJECTED')}>Reject</button></div>
          </div>)}
          <h3>Recent notifications</h3>
          {adminData.notifications.map(n=><div className="response-row" key={n.id}><span>{n.channel} · {n.recipient}</span><span className="pill">{n.status}</span></div>)}
        </div>
      }
    </section>

    <footer>Prototype only · For real emergencies, contact the treating hospital or licensed blood bank directly. Donor responses do not establish medical compatibility or availability.</footer>
  </main>
}

function Stat({label,value}){return <div className="stat"><strong>{value}</strong><span>{label}</span></div>}
function Field({label,children}){return <label className="field"><span>{label}</span>{children}</label>}
function formatError(error,fallback){
  return JSON.stringify(error.response?.data||fallback);
}
