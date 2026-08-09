/**
 * Monochrome workspace marks for the apps shown in the sidebar.
 * They inherit the surrounding text color via `currentColor`.
 */

type LogoProps = { className?: string };

export function GoogleDriveLogo({ className = "" }: LogoProps) {
  return (
    <svg className={className} viewBox="0 -1.5 20 20" fill="currentColor" aria-hidden="true">
      <g transform="translate(-204 -7280)">
        <path d="M204,7291.33301 L207.334,7297 L213.516,7286.51582 L210.182,7280.84882 L204,7291.33301 Z M216.755,7290.79427 L223.422,7290.79427 L217.334,7280 L210.667,7280 L216.755,7290.79427 Z M208.334,7296.68206 L211.667,7291.77557 L224,7291.77557 L220.667,7296.68206 L208.334,7296.68206 Z" />
      </g>
    </svg>
  );
}

export function GmailLogo({ className = "" }: LogoProps) {
  return (
    <svg className={className} viewBox="0 0 32 32" fill="currentColor" aria-hidden="true">
      <path d="M30.996 7.824v17.381c0 1.129-0.915 2.044-2.044 2.044h-4.772v-11.587l-8.179 6.136-8.179-6.136v11.588h-4.772c-1.129 0-2.044-0.915-2.044-2.044v-17.382c0-1.694 1.373-3.067 3.067-3.067 0.694 0 1.334 0.231 1.848 0.619l-0.008-0.006 10.088 7.567 10.088-7.567c0.506-0.383 1.146-0.613 1.84-0.613 1.694 0 3.067 1.373 3.067 3.067z" />
    </svg>
  );
}

export function GoogleCalendarLogo({ className = "" }: LogoProps) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M2,19c0,1.7,1.3,3,3,3h14c1.7,0,3-1.3,3-3v-8H2V19z M19,4h-2V3c0-0.6-0.4-1-1-1s-1,0.4-1,1v1H9V3c0-0.6-0.4-1-1-1S7,2.4,7,3v1H5C3.3,4,2,5.3,2,7v2h20V7C22,5.3,20.7,4,19,4z" />
    </svg>
  );
}

export function GoogleContactsLogo({ className = "" }: LogoProps) {
  return (
    <svg className={className} viewBox="0 0 32 32" fill="currentColor" aria-hidden="true">
      <path d="M16 15.503A5.041 5.041 0 1 0 16 5.42a5.041 5.041 0 0 0 0 10.083zm0 2.215c-6.703 0-11 3.699-11 5.5v3.363h22v-3.363c0-2.178-4.068-5.5-11-5.5z" />
    </svg>
  );
}

export function GoogleKeepLogo({ className = "" }: LogoProps) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M9 3V5M12 3V5M15 3V5M13 9H9M15 13H9M8.2 21H15.8C16.9201 21 17.4802 21 17.908 20.782C18.2843 20.5903 18.5903 20.2843 18.782 19.908C19 19.4802 19 18.9201 19 17.8V7.2C19 6.0799 19 5.51984 18.782 5.09202C18.5903 4.71569 18.2843 4.40973 17.908 4.21799C17.4802 4 16.9201 4 15.8 4H8.2C7.0799 4 6.51984 4 6.09202 4.21799C5.71569 4.40973 5.40973 4.71569 5.21799 5.09202C5 5.51984 5 6.07989 5 7.2V17.8C5 18.9201 5 19.4802 5.21799 19.908C5.40973 20.2843 5.71569 20.5903 6.09202 20.782C6.51984 21 7.07989 21 8.2 21Z"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
