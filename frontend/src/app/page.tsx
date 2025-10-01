'use client'

import { DataSection, TableData } from "@/components/data-section";
import { ChatSection } from "@/components/chat-section";
import { ChartSection } from "@/components/chart-section";
import { FilterChip } from "@/components/ui/filter-chip";
import { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL;

export default function Home() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [table, setTable] = useState<TableData | null>(null);
  const [originalTable, setOriginalTable] = useState<TableData | null>(null);
  const [sql, setSql] = useState<string | null>(null);
  const [viz, setViz] = useState<{ type: "bar" | "line"; x: string; y: string } | null>(null);
  const [queryError, setQueryError] = useState<string | null>(null);

  // Reset to original state
  const resetToOriginal = () => {
    setSql(null);
    setViz(null);
    setQueryError(null);
    if (originalTable) {
      setTable(originalTable);
    }
  };

  // Run query and update visualization
  useEffect(() => {
    async function runQueryAndPlanViz() {
      if (!sessionId || !sql) return;
      
      setQueryError(null);
      setViz(null);
      
      try {
        // Run SQL query
        const res = await fetch(`${API_BASE}/api/query`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: sessionId, sql }),
        });
        
        if (!res.ok) {
          const text = await res.text();
          setQueryError(text || `Query failed with ${res.status}`);
          window.dispatchEvent(new CustomEvent("chat-system", { detail: text }));
          return;
        }
        
        const json = await res.json() as TableData;
        setTable(json);

        // Plan visualization
        const vizRes = await fetch(`${API_BASE}/api/llm/viz`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ columns: json.columns, sql }),
        });
        
        if (vizRes.ok) {
          const v = await vizRes.json() as { type: string | null; x: string | null; y: string | null };
          if (v.type && v.x && v.y && (v.type === "bar" || v.type === "line")) {
            setViz({ type: v.type as any, x: v.x, y: v.y });
          }
        }
      } catch (e) {
        console.error('Query failed:', e);
        setQueryError('Failed to run query');
      }
    }
    runQueryAndPlanViz();
  }, [sessionId, sql]);

  return (
    <div className="flex min-h-screen flex-col gap-4 p-4">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <ChartSection table={table} viz={viz} sql={sql} />
        <ChatSection
          sessionId={sessionId}
          onApply={(newSql) => {
            setSql(newSql);
          }}
        />
      </div>

      <div className="flex items-center gap-3">
        {sql && (
          <FilterChip
            sql={sql}
            onClear={resetToOriginal}
          />
        )}
        {queryError && <span className="text-sm text-destructive">{queryError}</span>}
      </div>

      <DataSection
        table={table}
        activeSql={sql}
        onClearSql={resetToOriginal}
        onUploaded={(sid: string, t: TableData) => {
          setSessionId(sid);
          setTable(t);
          setOriginalTable(t);  // Store original data
          setSql(null);
          setViz(null);
          setQueryError(null);
        }}
      />
    </div>
  );
}