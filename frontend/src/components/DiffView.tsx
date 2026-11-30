export function DiffView({
  original,
  proposed,
  className
}: {
  original: string | null;
  proposed: string | null;
  className?: string;
}) {
  return (
    <div className={`diff-grid ${className ?? ""}`}>
      <div><label>Current policy</label><p>{original || "No existing text identified."}</p></div>
      <div className="proposed"><label>Draft proposal · not yet approved</label><p>{proposed || "No draft available."}</p></div>
    </div>
  );
}

