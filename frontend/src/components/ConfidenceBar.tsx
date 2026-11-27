export function ConfidenceBar({ value }: { value: number }) {
  const percent = Math.round(value * 100);
  return (
    <div className="confidence">
      <div className="confidence-track"><span style={{ width: `${percent}%` }} /></div>
      <span>{percent}% confidence</span>
    </div>
  );
}

