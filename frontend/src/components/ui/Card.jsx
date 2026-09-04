export function Card({ className = "", ...props }) {
  return <section className={`rounded-lg border border-[#d7c9aa] bg-[#fffaf0] p-4 shadow-sm ${className}`} {...props} />;
}
