import { useEffect, useRef, useState } from "react";

// Subscribes to the backend WebSocket fan-out. Returns {status, events, last}.
export function useWS(onEvent) {
  const [status, setStatus] = useState("connecting");
  const [events, setEvents] = useState([]);
  const cbRef = useRef(onEvent);
  cbRef.current = onEvent;

  useEffect(() => {
    let ws, closed = false, retry;
    const connect = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/ws`);
      ws.onopen = () => setStatus("live");
      ws.onclose = () => { setStatus("offline"); if (!closed) retry = setTimeout(connect, 2000); };
      ws.onmessage = (m) => {
        const evt = JSON.parse(m.data);
        setEvents((e) => [evt, ...e].slice(0, 80));
        cbRef.current && cbRef.current(evt);
      };
    };
    connect();
    return () => { closed = true; clearTimeout(retry); ws && ws.close(); };
  }, []);

  return { status, events };
}
