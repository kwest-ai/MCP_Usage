/** @type {import('next').NextConfig} */
const nextConfig = {
  // Disable React features that trigger Fast Refresh
  reactStrictMode: false,
  swcMinify: false,
  
  // Simple webpack configuration to disable Fast Refresh
  webpack: (config, { dev, isServer, webpack }) => {
    if (dev && !isServer) {
      // Remove React Refresh plugin
      config.plugins = config.plugins.filter(plugin => {
        return plugin.constructor.name !== 'ReactRefreshWebpackPlugin';
      });
      
      // Disable module hot replacement
      config.plugins.push(
        new webpack.DefinePlugin({
          'module.hot': JSON.stringify(false)
        })
      );
      
      // Disable caching to prevent rebuild triggers
      config.cache = false;
      
      // Long aggregation timeout to reduce rebuilds
      config.watchOptions = {
        aggregateTimeout: 30000,
        poll: false,
        ignored: /node_modules/
      };
    }
    
    return config;
  },
  
  // Disable experimental features
  experimental: {
    esmExternals: false
  },
  
  // Disable image optimization to prevent rebuilds
  images: {
    unoptimized: true
  },
  
  // Long inactive age for on-demand entries
  onDemandEntries: {
    maxInactiveAge: 24 * 60 * 60 * 1000, // 24 hours
    pagesBufferLength: 1
  },
  
  // API rewrites
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080'}/:path*`
      }
    ]
  }
}

module.exports = nextConfig