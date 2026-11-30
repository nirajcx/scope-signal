import * as React from "react";

export function ScopeSignalLogo({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect
        x="1"
        y="1"
        width="34"
        height="34"
        rx="9"
        className="fill-[#1E3A5F] dark:fill-[#1D4ED8]"
      />
      <rect
        x="1"
        y="1"
        width="34"
        height="34"
        rx="9"
        stroke="#A67C52"
        strokeOpacity="0.45"
        strokeWidth="1.25"
      />
      <path
        d="M8.5 18H12.5L15 11.5L18.5 24.5L21.5 14.5L23.5 18H27.5"
        stroke="#F8FAFC"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="27.5" cy="18" r="2" fill="#C89B6E" />
    </svg>
  );
}
