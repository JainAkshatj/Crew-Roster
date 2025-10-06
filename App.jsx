import React, { useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, PieChart, Pie, LineChart, Line, CartesianGrid, Legend, ResponsiveContainer
} from "recharts";
import { motion } from "framer-motion";

const API_BASE = "http://127.0.0.1:8080";

export default function App() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true); setError(null);
    try {
      const res = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      setData(json);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const ChartView = () => {
    if (!data) return null;
    const { rows=[], columns=[], chartType="table" } = data;

    if (!rows.length) return <div style={{color:"white"}}>No data.</div>;

    if (chartType === "line") {
      return (
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={rows}>
            <CartesianGrid strokeDasharray="3 3" stroke="#555"/>
            <XAxis dataKey={columns[0]} stroke="#fff"/>
            <YAxis stroke="#fff"/>
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey={columns[1]} stroke="#00ffcc" />
          </LineChart>
        </ResponsiveContainer>
      );
    }

    if (chartType === "bar") {
      return (
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={rows}>
            <CartesianGrid strokeDasharray="3 3" stroke="#555"/>
            <XAxis dataKey={columns[0]} stroke="#fff"/>
            <YAxis stroke="#fff"/>
            <Tooltip />
            <Legend />
            <Bar dataKey={columns[1]} fill="#ffcc00" />
          </BarChart>
        </ResponsiveContainer>
      );
    }

    if (chartType === "pie") {
      return (
        <ResponsiveContainer width="100%" height={300}>
          <PieChart>
            <Pie data={rows} dataKey={columns[1]} nameKey={columns[0]} outerRadius={100} fill="#ff66cc" label/>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      );
    }

    return (
      <div style={{overflowX:"auto"}}>
        <table style={{color:"#fff", borderCollapse:"collapse"}}>
          <thead>
            <tr>
              {columns.map(c=> <th key={c} style={{border:"1px solid #444", padding:"8px"}}>{c}</th>)}
            </tr>
          </thead>
          <tbody>
            {rows.map((r,i)=>(
              <tr key={i}>
                {columns.map(c=> <td key={c} style={{border:"1px solid #444", padding:"8px"}}>{r[c]}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  return (
    <div style={{maxWidth:900, margin:"40px auto", padding:16, fontFamily:"ui-sans-serif, system-ui", background:"#1a1a1a", color:"#fff", minHeight:"100vh"}}>
      <motion.h1 initial={{y:-50, opacity:0}} animate={{y:0, opacity:1}} transition={{duration:0.8, type:"spring"}} style={{textAlign:"center", color:"#00ffff", textShadow:"0 0 8px #00ffff"}}>Sales Data Chatbot</motion.h1>
      <motion.p initial={{opacity:0}} animate={{opacity:1}} transition={{delay:0.5}} style={{textAlign:"center", fontSize:16, color:"#ffcc00", marginBottom:20}}>Ask your business questions and get insights & charts instantly</motion.p>

      <form onSubmit={submit} style={{display:"flex", gap:8, marginBottom:16}}>
        <motion.input
          value={query}
          onChange={e=>setQuery(e.target.value)}
          placeholder="Type your question..."
          style={{flex:1, padding:12, borderRadius:8, border:"2px solid #00ffff", background:"#111", color:"#fff", outline:"none", textShadow:"0 0 4px #00ffff"}}
          whileFocus={{scale:1.02, boxShadow:"0 0 12px #00ffff"}}
        />
        <motion.button type="submit" disabled={loading} style={{padding:"12px 16px", borderRadius:8, border:"none", background:"#ff66cc", color:"#fff", fontWeight:600, cursor:"pointer"}}
          whileHover={{scale:1.05, boxShadow:"0 0 12px #ff66cc"}}
        >
          {loading ? "Thinking…" : "Ask"}
        </motion.button>
      </form>

      {error && <div style={{color:"crimson", marginBottom:12}}>{error}</div>}

      {data && (
        <motion.div initial={{opacity:0}} animate={{opacity:1}} transition={{duration:0.5}}>
          <div style={{marginBottom:8, fontWeight:600}}>Query Type: {data.queryType}</div>
          <div style={{marginBottom:8, fontWeight:600}}>Generated SQL</div>
          <pre style={{whiteSpace:"pre-wrap", background:"#222", padding:12, borderRadius:8, color:"#0ff"}}>{data.sql}</pre>

          <div style={{marginTop:16, marginBottom:8, fontWeight:600}}>Insight</div>
          <div style={{background:"#111", padding:12, borderRadius:8, color:"#d6b841ff"}}>{data.summary}</div>

          <div style={{marginTop:16, marginBottom:8, fontWeight:600}}>Visualization</div>
          <ChartView />
        </motion.div>
      )}
    </div>
  );
}
