#
# This file is the default set of rules to compile a Pebble application.
#
# Feel free to customize this to your needs.
#
import os.path

top = '.'
out = 'build'


def _check_proxy_permission(ctx, proxy_base):
    """Fail the build if the phone would block requests to PROXY_API_BASE.

    The app may only reach the Internet domains (and their subdomains) that
    usesPermissions in package.json declares.
    """
    import json as _json
    from urllib.parse import urlsplit

    host = urlsplit(proxy_base).hostname
    # Empty: demo mode. Local: a proxy under development, used from the emulator
    if not proxy_base or host in ('localhost', '127.0.0.1'):
        return
    with open(os.path.join(ctx.path.abspath(), 'package.json'), encoding='utf-8') as f:
        permissions = _json.load(f)['pebble'].get('usesPermissions', [])
    domains = [d for p in permissions if p['name'] == 'Internet'
               for d in p['parameters']['domains']]
    if not host or not any(host == d or host.endswith('.' + d) for d in domains):
        ctx.fatal('PROXY_API_BASE host is not an Internet domain in usesPermissions '
                  '(package.json), so the phone would block it. Declared: ' + ', '.join(domains))


def _generate_build_config(ctx):
    """Write src/pkjs/build_config.js from PROXY_API_BASE / PROXY_SECRET env vars."""
    import json as _json
    proxy_base = os.environ.get('PROXY_API_BASE', '')
    proxy_secret = os.environ.get('PROXY_SECRET', '')
    _check_proxy_permission(ctx, proxy_base)

    contents = (
        '// Generated at build time from env vars. Do not edit.\n'
        'module.exports = {\n'
        '  PROXY_API_BASE: ' + _json.dumps(proxy_base) + ',\n'
        '  PROXY_SECRET: ' + _json.dumps(proxy_secret) + ',\n'
        '};\n'
    )
    out_path = os.path.join(ctx.path.abspath(), 'src', 'pkjs', 'build_config.js')
    with open(out_path, 'w') as f:
        f.write(contents)


def options(ctx):
    ctx.load('pebble_sdk')


def configure(ctx):
    """
    This method is used to configure your build. ctx.load(`pebble_sdk`) automatically configures
    a build for each valid platform in `targetPlatforms`. Platform-specific configuration: add your
    change after calling ctx.load('pebble_sdk') and make sure to set the correct environment first.
    Universal configuration: add your change prior to calling ctx.load('pebble_sdk').
    """
    ctx.load('pebble_sdk')


def build(ctx):
    ctx.load('pebble_sdk')

    build_worker = os.path.exists('worker_src')
    binaries = []

    cached_env = ctx.env
    for platform in ctx.env.TARGET_PLATFORMS:
        ctx.env = ctx.all_envs[platform]
        ctx.set_group(ctx.env.PLATFORM_NAME)
        app_elf = '{}/pebble-app.elf'.format(ctx.env.BUILD_DIR)
        ctx.pbl_build(source=ctx.path.ant_glob('src/c/**/*.c'), target=app_elf, bin_type='app')

        if build_worker:
            worker_elf = '{}/pebble-worker.elf'.format(ctx.env.BUILD_DIR)
            binaries.append({'platform': platform, 'app_elf': app_elf, 'worker_elf': worker_elf})
            ctx.pbl_build(source=ctx.path.ant_glob('worker_src/c/**/*.c'),
                          target=worker_elf,
                          bin_type='worker')
        else:
            binaries.append({'platform': platform, 'app_elf': app_elf})
    ctx.env = cached_env

    _generate_build_config(ctx)

    ctx.set_group('bundle')
    ctx.pbl_bundle(binaries=binaries,
                   js=ctx.path.ant_glob(['src/pkjs/**/*.js',
                                         'src/pkjs/**/*.json',
                                         'src/common/**/*.js']),
                   js_entry_file='src/pkjs/index.js')
