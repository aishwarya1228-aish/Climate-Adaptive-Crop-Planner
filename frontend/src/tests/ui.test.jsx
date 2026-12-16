import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Badge, Card, EmptyState, ScoreBar } from "../components/ui.jsx";

describe("shared UI components", () => {
  it("renders card title and content", () => {
    render(<Card title="Current weather" subtitle="live data">Body content</Card>);
    expect(screen.getByText("Current weather")).toBeInTheDocument();
    expect(screen.getByText("Body content")).toBeInTheDocument();
  });

  it("renders badge and score bar with accessible label", () => {
    render(
      <div>
        <Badge tone="gold">Highly suitable</Badge>
        <ScoreBar score={82} />
      </div>
    );
    expect(screen.getByText("Highly suitable")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /suitability score 82/i })).toBeInTheDocument();
  });

  it("renders empty state message", () => {
    render(<EmptyState message="No soil records yet." />);
    expect(screen.getByText("No soil records yet.")).toBeInTheDocument();
  });
});
