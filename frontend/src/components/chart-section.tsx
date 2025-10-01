"use client";

import dynamic from "next/dynamic";
import { Card } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { useMemo } from "react";

const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

type TableData = { columns: string[]; rows: any[][] };

type Props = {
  table: TableData | null;
  viz: { type: "bar" | "line"; x: string; y: string } | null;
  sql?: string | null;
};

export function ChartSection({ table, viz, sql }: Props) {
  const canViz = table && viz && table.columns.includes(viz.x) && table.columns.includes(viz.y);

  return (
    <Card className="h-[28rem] p-4 overflow-hidden">
      <div className="mb-2 flex items-center justify-between gap-3">
        <h2 className="text-lg font-semibold">Chart</h2>
        {sql && <div className="truncate text-xs text-muted-foreground max-w-[60%]">{sql}</div>}
      </div>
      <Separator className="mb-4" />
      {!canViz ? (
        <div className="h-full w-full flex items-center justify-center text-sm text-muted-foreground">
          Visualization not available
        </div>
      ) : (
        <Plot
          data={[
            viz!.type === "bar"
              ? { type: "bar", x: table!.rows.map((r) => r[table!.columns.indexOf(viz!.x)]), y: table!.rows.map((r) => r[table!.columns.indexOf(viz!.y)] as number) }
              : { type: "scatter", mode: "lines+markers", x: table!.rows.map((r) => r[table!.columns.indexOf(viz!.x)]), y: table!.rows.map((r) => r[table!.columns.indexOf(viz!.y)] as number) },
          ]}
          layout={{
            autosize: true,
            margin: { t: 30, r: 30, b: 50, l: 50 },
            yaxis: { automargin: true, rangemode: 'tozero' },
            xaxis: { automargin: true },
            bargap: 0.3,  // Add space between bars
            height: 300   // Reduce overall height
          }}
          style={{ width: "100%", height: "100%" }}
          useResizeHandler
        />
      )}
    </Card>
  );
}
