export function Input({ className = "", ...props }) {
  return <input className={`min-h-10 w-full rounded-md border border-[#cbbd9f] bg-white px-3 py-2 outline-none focus:ring-2 focus:ring-[#355c4a] ${className}`} {...props} />;
}
