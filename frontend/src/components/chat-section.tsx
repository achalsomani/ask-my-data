"use client";

import { useEffect, useState } from "react";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

const API_BASE = process.env.NEXT_PUBLIC_API_URL;

type Props = {
  sessionId: string | null;
  onApply: (sql: string) => void;
};

export function ChatSection({ sessionId, onApply }: Props) {
  const [prompt, setPrompt] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<{ type: "user" | "sql" | "error" | "system"; text: string }[]>([]);

  async function submit() {
    setError(null);
    if (!sessionId) {
      setError("Upload data first.");
      return;
    }
    if (!prompt.trim()) return;
    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/llm/sql`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, prompt }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `Failed with ${res.status}`);
      }
      const json = (await res.json()) as { sql: string };
      onApply(json.sql);
      setHistory((h) => [...h, { type: "user", text: prompt }, { type: "sql", text: json.sql }]);
      setPrompt("");
    } catch (e: any) {
      const msg = String(e.message || e);
      setError(null);
      setHistory((h) => [...h, { type: "user", text: prompt }, { type: "error", text: msg }]);
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    function onSystem(evt: Event) {
      const anyEvt = evt as CustomEvent<string>;
      if (anyEvt.detail) setHistory((h) => [...h, { type: "system", text: anyEvt.detail! }]);
    }
    window.addEventListener("chat-system", onSystem as any);
    return () => window.removeEventListener("chat-system", onSystem as any);
  }, []);

  return (
    <Card className="h-[28rem] p-4">
      <h2 className="mb-2 text-lg font-semibold">Chat</h2>
      <Separator className="mb-4" />
      <div className="flex h-[calc(24rem-2rem)] flex-col gap-3">
        <div className="flex-1 overflow-auto rounded border p-3 text-xs space-y-2">
          {history.length === 0 ? (
            <div className="text-muted-foreground">No messages yet.</div>
          ) : (
            history.map((m, i) => {
              if (m.type === "user") return <div key={i}><span className="font-medium">You:</span> {m.text}</div>;
              if (m.type === "sql") return <div key={i} className="truncate"><span className="font-medium">SQL:</span> {m.text}</div>;
              if (m.type === "error") return <div key={i} className="text-destructive">{m.text}</div>;
              return <div key={i} className="text-muted-foreground">{m.text}</div>;
            })
          )}
        </div>
        <Textarea
          value={prompt}
          onChange={(e) => setPrompt(e.currentTarget.value)}
          placeholder="Ask about your data... (e.g., total sales by region)"
          className="min-h-[8rem]"
        />
        <div className="flex items-center gap-3">
          <Button onClick={submit} disabled={isLoading || !sessionId}>
            {isLoading ? "Thinking..." : "Generate SQL"}
          </Button>
          {error && <span className="text-sm text-destructive">{error}</span>}
        </div>
      </div>
    </Card>
  );
}
