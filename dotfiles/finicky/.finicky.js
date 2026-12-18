export default {
  defaultBrowser: {
    name: "Google Chrome",
    profile: "Profile 4",
  },
  handlers: [
    {
      match: /^https?:\/\/accounts\.google\.com\/o\/oauth2/,
      browser: "Google Chrome",
    },
    {
      match: [
        /(^|\.)mvst\.(co|dev)$/,
        /(^|\.)clients-mvst\.co$/,
        "mvst.awsapps.com/*",
        "mvst-jf.sentry.io/*",
        /(^|\.)freework\.com$/,
        /(^|\.)factorialhr\.com$/,
        /(^|\.)loom\.com$/,
        /(^|\.)storyblok\.com$/,
        /^notes\.granola\.ai$/,
        (url) => url.host === "linear.app" && /^\/mvst(\/|$)/.test(url.pathname),
        (url) => url.host === "github.com" && /^\/mvstgmbh(\/|$)/i.test(url.pathname),
      ].map((pattern) =>
        pattern instanceof RegExp ? (url) => pattern.test(url.host) : pattern,
      ),
      browser: { name: "Google Chrome", profile: "Profile 4" },
    },
    {
      match: (url) => /(^|\.)raycast\.com$/.test(url.host),
      browser: { name: "Google Chrome", profile: "Profile 3" },
    },
    {
      match: (url) => /(^|\.)diariodemallorca\.es$/.test(url.host),
      browser: { name: "Google Chrome", profile: "Profile 3" },
    },
    {
      match: (url) => /(^|\.)aws\.amazon\.com$/.test(url.host),
      browser: "Google Chrome",
    },
    {
      match: /^https?:\/\/(localhost|127\.0\.0\.1)([:/]|$)/,
      browser: "Google Chrome",
    },
    {
      match: /(^|\.)notion\.so/,
      browser: "Notion",
    },
  ],
};
