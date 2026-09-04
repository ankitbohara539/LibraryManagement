export function Button({ variant = "primary", className = "", loading = false, children, ...props }) {
  const styles = {
    primary: "bg-[#355c4a] text-white hover:bg-[#284639]",
    secondary: "bg-[#e6dcc3] text-[#293241] hover:bg-[#d8c9a8]",
    danger: "bg-[#9f3a38] text-white hover:bg-[#812d2c]",
  };
  return (
    <button
      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-semibold transition disabled:opacity-50 ${styles[variant]} ${className}`}
      {...props}
    >
      {loading && <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />}
      {children}
    </button>
  );
}
