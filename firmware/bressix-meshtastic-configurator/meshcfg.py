#!/usr/bin/env python3
"""BRESSIX Meshtastic Configurator v0.3.5.0.

Python >=3.11. Configure existing firmware via Meshtastic CLI.
Dry-run by default; only uncommented TOML fields are applied.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
import tempfile
from datetime import datetime

# Supported value types: bool, str, uint, int, float, enum. No arbitrary CLI flags.
REGIONS = set('US EU_433 EU_868 EU_866 EU_N_868 CN JP ANZ ANZ_433 KR TW RU IN NZ_865 TH LORA_24 UA_433 MY_433 MY_919 SG_923 KZ_433 KZ_863 BR_902 NP_865 PH_433 PH_868 PH_915 ITU1_2M ITU2_2M ITU3_2M ITU2_125CM ITU1_70CM ITU2_70CM ITU3_70CM'.split())
PRESETS = set('LONG_FAST LONG_MODERATE LONG_TURBO MEDIUM_SLOW MEDIUM_FAST MEDIUM_TURBO SHORT_SLOW SHORT_FAST SHORT_TURBO LITE_FAST LITE_SLOW NARROW_FAST NARROW_SLOW TINY_FAST TINY_SLOW LONG_SLOW VERY_LONG_SLOW'.split())
ROLES = set('CLIENT CLIENT_MUTE CLIENT_HIDDEN CLIENT_BASE ROUTER REPEATER TRACKER SENSOR TAK LOST_AND_FOUND'.split())
REBROADCAST = set('ALL ALL_SKIP_DECODING LOCAL_ONLY KNOWN_ONLY NONE CORE_PORTNUMS_ONLY'.split())
GPS_MODES = {'ENABLED', 'DISABLED', 'NOT_PRESENT'}

def s(kind: str, **kwargs): return (kind, kwargs)

# Explicit field allowlist. Unknown active keys are rejected.
FIELDS = {
    'device': {
        'role': s('enum', values=ROLES),
        'rebroadcast_mode': s('enum', values=REBROADCAST),
        'tzdef': s('str', max_bytes=80),
        'node_info_broadcast_secs': s('uint', max=4294967295),
        'led_heartbeat_disabled': s('bool'),
        'button_gpio': s('uint', max=255),
        'buzzer_gpio': s('uint', max=255),
        'double_tap_as_button_press': s('bool'),
    },
    'lora': {
        'region': s('enum', values=REGIONS),
        'modem_preset': s('enum', values=PRESETS),
        'use_preset': s('bool'),
        'channel_num': s('uint', max=255),
        'tx_power': s('uint', max=30),
        'tx_enabled': s('bool'),
        'hop_limit': s('uint', min=1, max=7),
        'sx126x_rx_boosted_gain': s('bool'),
        'ignore_mqtt': s('bool'),
        'config_ok_to_mqtt': s('bool'),
        'override_duty_cycle': s('bool'),
        'bandwidth': s('uint', values={8,10,16,21,31,42,62,125,250,500}),
        'spread_factor': s('uint', min=5, max=12),
        'coding_rate': s('uint', min=4, max=8),
        'frequency_offset': s('float', min=-1000000, max=1000000),
        'override_frequency': s('float', min=0, max=10000),
    },
    'position': {
        'gps_mode': s('enum', values=GPS_MODES),
        'fixed_position': s('bool'),
        # Coordinates use --setlat/--setlon/--setalt instead of --set.
        'latitude': s('float', min=-90, max=90),
        'longitude': s('float', min=-180, max=180),
        'altitude': s('int', min=-500, max=9000),
        'position_broadcast_secs': s('uint', max=4294967295),
        'gps_update_interval': s('uint', max=4294967295),
        'position_broadcast_smart_enabled': s('bool'),
        'broadcast_smart_minimum_distance': s('uint', max=1000000),
        'broadcast_smart_minimum_interval_secs': s('uint', max=4294967295),
        'rx_gpio': s('uint', max=255),
        'tx_gpio': s('uint', max=255),
    },
    'power': {
        'is_power_saving': s('bool'),
        'on_battery_shutdown_after_secs': s('uint', max=4294967295),
        'wait_bluetooth_secs': s('uint', max=4294967295),
        'sds_secs': s('uint', max=4294967295),
        'ls_secs': s('uint', max=4294967295),
        'min_wake_secs': s('uint', max=4294967295),
        'adc_multiplier_override': s('float', min=0, max=1000),
    },
    'network': {
        'wifi_enabled': s('bool'),
        'wifi_ssid': s('str', max_bytes=32),
        'wifi_psk': s('str', max_bytes=63),
        'eth_enabled': s('bool'),
        'ntp_server': s('str', max_bytes=128),
        'rsyslog_server': s('str', max_bytes=128),
    },
    'bluetooth': {
        'enabled': s('bool'),
        'mode': s('enum', values={'RANDOM_PIN','FIXED_PIN','NO_PIN'}),
        'fixed_pin': s('uint', max=999999),
    },
    'display': {
        'screen_on_secs': s('uint', max=4294967295),
        'auto_screen_carousel_secs': s('uint', max=4294967295),
        'flip_screen': s('bool'),
        'use_12h_clock': s('bool'),
        'enable_message_bubbles': s('bool'),
    },
    'security': {
        'is_managed': s('bool'),
        'serial_enabled': s('bool'),
        'debug_log_api_enabled': s('bool'),
    },
    'mqtt': {
        'enabled': s('bool'),
        'address': s('str', max_bytes=128),
        'username': s('str', max_bytes=64),
        'password': s('str', max_bytes=64),
        'encryption_enabled': s('bool'),
        'json_enabled': s('bool'),
        'tls_enabled': s('bool'),
        'root': s('str', max_bytes=32),
        'proxy_to_client_enabled': s('bool'),
        'map_reporting_enabled': s('bool'),
    },
    'telemetry': {
        'device_telemetry_enabled': s('bool'),
        'device_update_interval': s('uint', max=4294967295),
        'environment_measurement_enabled': s('bool'),
        'environment_screen_enabled': s('bool'),
        'environment_update_interval': s('uint', max=4294967295),
        'environment_display_fahrenheit': s('bool'),
        'air_quality_enabled': s('bool'),
        'air_quality_interval': s('uint', max=4294967295),
        'power_measurement_enabled': s('bool'),
        'power_update_interval': s('uint', max=4294967295),
        'health_measurement_enabled': s('bool'),
        'health_update_interval': s('uint', max=4294967295),
    },
    'neighbor_info': {'enabled':s('bool'), 'update_interval':s('uint', max=4294967295), 'transmit_over_lora':s('bool')},
    'range_test': {'enabled':s('bool'), 'sender':s('uint', max=4294967295), 'save':s('bool')},
    'store_forward': {'enabled':s('bool'), 'heartbeat':s('bool'), 'records':s('uint', max=4294967295)},
    'serial': {'enabled':s('bool'), 'echo':s('bool'), 'rx_pin':s('uint',max=255), 'tx_pin':s('uint',max=255), 'baud':s('enum',values={'BAUD_DEFAULT','BAUD_110','BAUD_300','BAUD_600','BAUD_1200','BAUD_2400','BAUD_4800','BAUD_9600','BAUD_19200','BAUD_38400','BAUD_57600','BAUD_115200','BAUD_230400','BAUD_460800','BAUD_576000','BAUD_921600'})},
    'external_notification': {'enabled':s('bool'), 'output_ms':s('uint',max=4294967295), 'active':s('bool'), 'alert_message':s('bool'), 'alert_message_vibra':s('bool'), 'alert_message_buzzer':s('bool')},
    'paxcounter': {'enabled':s('bool'), 'paxcounter_update_interval':s('uint',max=4294967295)},
    'canned_message': {'enabled':s('bool')},
    'detection_sensor': {'enabled':s('bool'), 'monitor_pin':s('uint',max=255), 'name':s('str',max_bytes=20)},
    'ambient_lighting': {'led_state':s('bool'), 'current':s('uint',max=255), 'red':s('uint',max=255), 'green':s('uint',max=255), 'blue':s('uint',max=255)},
    'statusmessage': {'node_status':s('str',max_bytes=80)},
}

# These categories are documented but cannot be applied in this version.
DOCUMENT_ONLY = {'channels', 'audio', 'remote_hardware', 'traffic_management', 'tak', 'mesh_beacon'}
SEC_ORDER = ['device','position','power','network','bluetooth','display','security','mqtt','telemetry',
             'neighbor_info','range_test','store_forward','serial','external_notification',
             'paxcounter','canned_message','detection_sensor','ambient_lighting','statusmessage','lora']

class ConfigError(ValueError): pass


def check(field: str, val, spec):
    kind, opt = spec
    if kind == 'bool':
        if type(val) is not bool: raise ConfigError(f'{field}: expected true/false')
    elif kind == 'str':
        if not isinstance(val, str) or not val.strip(): raise ConfigError(f'{field}: non-empty string required when enabled')
        if len(val.encode('utf-8')) > opt['max_bytes']: raise ConfigError(f'{field}: exceeds {opt["max_bytes"]} UTF-8 bytes')
    elif kind == 'enum':
        if type(val) is not str or val not in opt['values']:
            raise ConfigError(f'{field}: invalid enum {val!r}; options: {", ".join(sorted(opt["values"]))}')
    elif kind in ('uint','int'):
        if type(val) is not int: raise ConfigError(f'{field}: expected integer')
    elif kind == 'float':
        if type(val) not in (float,int): raise ConfigError(f'{field}: expected number')
    if kind in ('uint','int','float'):
        if val < opt.get('min', 0 if kind == 'uint' else float('-inf')) or val > opt.get('max',float('inf')):
            raise ConfigError(f'{field}: out of accepted range')
        if 'values' in opt and val not in opt['values']: raise ConfigError(f'{field}: value not allowed: {val}')


def plan(doc):
    if set(doc) - {'basic','advanced'}: raise ConfigError('Only [basic.*] and [advanced.*] are allowed')
    if 'basic' not in doc or not isinstance(doc['basic'],dict): raise ConfigError('Missing [basic] section')
    result = {}; warn=[]
    for level in ('basic','advanced'):
        tables = doc.get(level, {})
        if not isinstance(tables,dict): raise ConfigError(f'[{level}] must contain subtables')
        for section, values in tables.items():
            if not isinstance(values,dict): raise ConfigError(f'[{level}.{section}] must be a table')
            if section == 'identity':
                if level != 'basic': raise ConfigError('Identity is only allowed in [basic.identity]')
                for key,val in values.items():
                    if key not in {'long_name','short_name'}: raise ConfigError(f'Unsupported field: {level}.{section}.{key}')
                    if key in result: raise ConfigError(f'Duplicate field: {key}')
                    result[key]=val
                continue
            if section in DOCUMENT_ONLY:
                if values: raise ConfigError(f'[{level}.{section}] is documentation-only in this version; active fields are not supported')
                continue
            if section not in FIELDS: raise ConfigError(f'Unknown category: [{level}.{section}]')
            for key,val in values.items():
                if key not in FIELDS[section]: raise ConfigError(f'Unsupported field: {level}.{section}.{key}')
                full=f'{section}.{key}'
                if full in result: raise ConfigError(f'Duplicate field in Basic/Advanced: {full}')
                check(full,val,FIELDS[section][key]); result[full]=val
    for field,maxlen in [('long_name',39),('short_name',4)]:
        v=result.get(field)
        if type(v) is not str or not v.strip(): raise ConfigError(f'basic.identity.{field} is required and cannot be empty')
        if len(v.encode('utf-8'))>maxlen: raise ConfigError(f'basic.identity.{field} exceeds {maxlen} UTF-8 bytes')
    if not re.fullmatch(r'[A-Za-z0-9]{1,4}',result['short_name']): raise ConfigError('basic.identity.short_name: use 1–4 ASCII letters/digits')
    if 'lora.region' not in result: raise ConfigError('basic.lora.region is required')
    coords={'position.latitude','position.longitude','position.altitude'}
    present=coords & set(result)
    if result.get('position.fixed_position') is True:
        if present != coords:
            raise ConfigError('position.fixed_position=true requires active latitude, longitude and altitude')
    elif present:
        raise ConfigError('Explicit coordinates require position.fixed_position=true (avoids changing mobile node location)')
    if result.get('lora.use_preset') is False and 'lora.modem_preset' in result:
        warn.append('use_preset=false ignores modem_preset; review custom modem settings')
    if result.get('lora.tx_power',0)>22:
        warn.append('Power >22 dBm: check radio/antenna capability and local limits')
    if result.get('lora.channel_num',0)>0:
        warn.append('Fixed frequency slot: other nodes must use a compatible slot/radio')
    if result.get('lora.region')=='ANZ':
        warn.append('ANZ region selected for reference network; verify local rules and operating frequency')
    if result.get('position.gps_mode')=='ENABLED':
        warn.append('gps_mode=ENABLED requires compatible GNSS hardware; comment this field or use NOT_PRESENT on devices without GPS')
    if result.get('network.wifi_enabled') is True and not result.get('network.wifi_ssid'):
        warn.append('Wi-Fi enabled without SSID in this file: existing SSID will be preserved if available')
    if result.get('bluetooth.enabled') is False:
        warn.append('Bluetooth disabled: manage via USB or another available interface')
    if any(x in result for x in ('mqtt.password','network.wifi_psk')):
        warn.append('Configuration contains credentials: do not publish the TOML or command logs')
    return result,warn


def cmds(values):
    # Combine --set operations to minimize reconnections and reboots.
    out=[]
    if 'long_name' in values: out.append(['--set-owner',values['long_name']])
    if 'short_name' in values: out.append(['--set-owner-short',values['short_name']])
    grouped=[]
    special={'position.latitude','position.longitude','position.altitude'}
    for section in SEC_ORDER:
        for field,val in values.items():
            if not field.startswith(section+'.') or field in special: continue
            if type(val) is bool: val='true' if val else 'false'
            grouped += ['--set',field,str(val)]
    if 'position.latitude' in values:
        # Meshtastic CLI sets a fixed position with --setlat/--setlon/--setalt.
        grouped += ['--setlat',str(values['position.latitude']),
                    '--setlon',str(values['position.longitude']),
                    '--setalt',str(values['position.altitude'])]
    if grouped: out.append(grouped)
    return out


# CLI --info embeds JSON blocks after textual markers. Never print raw --info:
# it can contain security.privateKey, channel PSKs and passwords.
INFO_TAGS = {'Preferences:':'config', 'Module preferences:':'module',
             'Nodes in mesh:':'nodes', 'My info:':'my', 'Metadata:':'metadata'}
SECRET_FIELDS = {'network.wifi_psk','mqtt.password','bluetooth.fixed_pin'}
SECTION_ALIASES = {'neighbor_info':'neighborInfo', 'range_test':'rangeTest',
                   'store_forward':'storeForward', 'external_notification':'externalNotification',
                   'canned_message':'cannedMessage', 'detection_sensor':'detectionSensor',
                   'ambient_lighting':'ambientLighting'}
MODULES = {'mqtt','telemetry','neighbor_info','range_test','store_forward','serial',
           'external_notification','paxcounter','canned_message','detection_sensor',
           'ambient_lighting','statusmessage'}


def camel(name):
    words=name.split('_')
    return words[0]+''.join(w[:1].upper()+w[1:] for w in words[1:])


def decode_info(raw):
    decoder=json.JSONDecoder()
    parsed={}
    for label,kind in INFO_TAGS.items():
        idx=raw.find(label)
        if idx < 0: continue
        tail=raw[idx+len(label):].lstrip()
        try: parsed[kind],_=decoder.raw_decode(tail)
        except (ValueError,TypeError): pass
    if not isinstance(parsed.get('config'),dict) or not isinstance(parsed.get('module'),dict):
        raise ConfigError('incomplete --info response: unable to parse Preferences and Module preferences')
    # Use local node number when available; fall back to the Owner header.
    user={}
    my=parsed.get('my',{})
    nodes=parsed.get('nodes',{})
    if isinstance(my,dict) and isinstance(nodes,dict):
        num=my.get('myNodeNum')
        for node in nodes.values():
            if isinstance(node,dict) and node.get('num') == num:
                user=node.get('user',{}) or {}
                break
    if not user:
        m=re.search(r'^Owner:\s*(.*?)\s*\(([^()]*)\)\s*$',raw,re.M)
        if m: user={'longName':m.group(1),'shortName':m.group(2)}
    parsed['owner']=user
    parsed['channels']=[]
    for match in re.finditer(r'^\s*Index\s+(\d+):\s+([^\n{]*?)\s*(\{[^\n]*\})?\s*$',raw,re.M):
        index=int(match.group(1))
        headline=match.group(2).strip()
        payload={}
        if match.group(3):
            try: payload=json.loads(match.group(3))
            except ValueError: pass
        # Do not include the PSK in channel descriptions.
        summary=re.sub(r'\s*psk=\S+','',headline).strip() or 'configured'
        parsed['channels'].append({'index':index,'summary':summary,'psk':payload.get('psk')})
    return parsed


def read_info(exe,port):
    proc=subprocess.run([exe,'--port',port,'--info'],text=True,
                        stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if proc.returncode:
        raise ConfigError(f'failed to query --info (exit code {proc.returncode}); check port/firmware')
    return decode_info(proc.stdout)


def state_value(info,field):
    if field in ('long_name','short_name'):
        return info.get('owner',{}).get('longName' if field=='long_name' else 'shortName',None)
    section,key=field.split('.',1)
    root=info['module'] if section in MODULES else info['config']
    node=root.get(SECTION_ALIASES.get(section,section))
    if not isinstance(node,dict): return None
    alias={'serial.rx_pin':'rxd','serial.tx_pin':'txd'}
    k=alias.get(field,camel(key))
    return node.get(k)


def compare_one(field,expected,actual):
    if actual is None: return 'unknown'
    if type(expected) is bool: return 'same' if type(actual) is bool and actual==expected else 'different'
    if type(expected) in (int,float):
        if type(actual) not in (int,float) or type(actual) is bool: return 'different'
        if abs(float(actual)-float(expected)) <= 1e-6: return 'same'
        # Zero is a firmware-default sentinel; reads may return the resolved value.
        # Do not assume identical normalization across all Meshtastic versions.
        if expected == 0 and field in {'lora.tx_power','telemetry.device_update_interval'}:
            return 'indeterminate'
        return 'different'
    return 'same' if actual==expected else 'different'


def compare(values,info):
    return {f:(state_value(info,f),compare_one(f,v,state_value(info,f))) for f,v in values.items()}


def safe_repr(field,value):
    if field in SECRET_FIELDS or 'psk' in field.lower() or 'private_key' in field.lower():
        return '<hidden>'
    txt=repr(value)
    return txt if len(txt)<=65 else txt[:62]+'...'


def show_diff(values,comparison):
    print('\nCOMPARISON (current → desired)')
    counts={k:0 for k in ('same','different','unknown','indeterminate')}
    for field,(actual,status) in comparison.items():
        counts[status]+=1
        marker={'same':'OK','different':'CHANGE','unknown':'UNAVAILABLE',
                'indeterminate':'DEFAULT/AMBIG.'}[status]
        print(f'  [{marker:<15}] {field:<39} {safe_repr(field,actual)} → {safe_repr(field,values[field])}')
    print('Summary:', ' | '.join(f'{k}={v}' for k,v in counts.items()))
    return counts


def build_delta(values,comparison):
    # Write unknown/indeterminate fields because we cannot confirm a match.
    return {f:v for f,v in values.items() if comparison[f][1]!='same'}


def show_commands(exe,port,commands,delta):
    for command in commands:
        # Never show passwords, PINs or PSKs in the displayed shell command.
        if any(f in delta for f in SECRET_FIELDS):
            print('PLAN: configuration command contains credentials (hidden)')
        else:
            print('PLAN:',shlex.join([exe,'--port',port,*command]))


def backup_filename(info, when=None):
    """Use the node identity *before* writes, avoiding serial-port-based names.

    The backup remains protected by O_EXCL, so an existing file is never replaced.
    """
    when = when or datetime.now()
    owner = info.get('owner') or {}
    metadata = info.get('metadata') or {}

    def safe_part(value, fallback):
        value = str(value).strip() if value is not None else ''
        # Limit basename components and reject separators, whitespace and shell punctuation.
        value = re.sub(r'[^A-Za-z0-9_-]+', '_', value).strip('_-')[:64]
        return value or fallback

    short = safe_part(owner.get('shortName'), 'UNKNOWN')
    hardware = safe_part(metadata.get('hwModel'), 'UNKNOWN_HW')
    stamp = when.strftime('%Y%m%d_%H%M%S')
    return f'{short}_{hardware}_{stamp}.yaml'



def export_backup(exe, port, info, backup_dir):
    """Create a private, non-overwriting YAML export of the node configuration."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    fn = backup_dir / backup_filename(info)
    # O_EXCL prevents overwriting an existing backup, including a same-second collision.
    fd = os.open(fn, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            result = subprocess.run(
                [exe, '--port', port, '--export-config'],
                stdout=f, stderr=subprocess.PIPE, text=True, check=False,
            )
        if result.returncode != 0 or fn.stat().st_size == 0:
            raise ConfigError('Meshtastic configuration export failed or returned an empty file')
    except BaseException:
        fn.unlink(missing_ok=True)
        raise
    return fn


# Only this exact location is currently defined by the official Meshtastic
# YAML exporter. Unknown placements of identity fields fail closed.
IDENTITY_KEYS = {'privatekey', 'publickey'}


def identity_key_name(name):
    return isinstance(name, str) and name.replace('_', '').lower() in IDENTITY_KEYS


def load_yaml_backup(path):
    """Load official Meshtastic YAML safely and validate the supported shape."""
    try:
        import yaml
    except ImportError as exc:
        raise ConfigError('PyYAML is required for YAML restore (install meshtastic[cli])') from exc
    try:
        raw = path.read_bytes()
        data = yaml.safe_load(raw)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ConfigError(f'Cannot read valid YAML backup: {exc}') from exc
    if not isinstance(data, dict) or not data:
        raise ConfigError('YAML backup must be a nonempty mapping')
    if not ({'owner', 'owner_short', 'channel_url', 'channelUrl', 'config', 'module_config', 'location'} & data.keys()):
        raise ConfigError('YAML does not appear to be a Meshtastic configuration export')
    conf = data.get('config', {})
    if not isinstance(conf, dict):
        raise ConfigError('YAML config must be a mapping')
    if 'module_config' in data and not isinstance(data['module_config'], dict):
        raise ConfigError('YAML module_config must be a mapping')
    security = conf.get('security', {})
    if not isinstance(security, dict):
        raise ConfigError('YAML config.security must be a mapping')
    keys = [key for key in security if identity_key_name(key)]
    # Refuse unfamiliar identity-key placement. Otherwise filtering might miss a key.
    def scan(obj, route=()):
        if isinstance(obj, dict):
            for key, value in obj.items():
                loc = route + (key,)
                if identity_key_name(key) and route != ('config', 'security'):
                    raise ConfigError('Identity key at unsupported YAML location: ' + '.'.join(map(str, loc)))
                scan(value, loc)
        elif isinstance(obj, list):
            for index, value in enumerate(obj):
                scan(value, route + (index,))
    scan(data)
    return data, keys


def confirm_identity():
    """An explicit opt-in, independent of --yes."""
    answer = input('Import identity keys from YAML backup? [y/N]: ').strip().lower()
    return answer in ('y', 'yes')


def configure_yaml(exe, port, source, data, identity_keys, import_keys):
    """Restore via Meshtastic CLI, using a private temporary YAML if keys are removed."""
    if not identity_keys or import_keys:
        target = source
        cleanup = None
    else:
        import yaml
        conf = data['config']
        security = conf['security']
        for key in identity_keys:
            security.pop(key, None)
        if not security:
            conf.pop('security', None)
        if not conf:
            data.pop('config', None)
        fd, cleanup = tempfile.mkstemp(prefix='meshcfg-restore-', suffix='.yaml')
        target = Path(cleanup)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                yaml.safe_dump(data, stream, allow_unicode=True, sort_keys=False)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
    try:
        proc = subprocess.run([exe, '--port', port, '--configure', str(target)],
                              capture_output=True, text=True, check=False)
        if proc.returncode:
            # The CLI may print credentials; do not echo raw stderr/stdout.
            raise ConfigError(f'Meshtastic YAML restore failed (CLI exit code {proc.returncode})')
    finally:
        if cleanup is not None:
            target.unlink(missing_ok=True)


def confirm_apply(port):
    """Conventional [y/N] prompt; default is no."""
    answer=input(f'Apply changes to node on {port}? [y/N]: ').strip().lower()
    return answer in ('y', 'yes')


# Inspection views are read-only and derive exclusively from --info.
# The raw --info dump can include channel PSKs and private identity keys.
SENSITIVE_LEAVES = {'privatekey', 'password', 'username', 'wifipsk', 'psk', 'fixedpin',
                    'adminkey', 'secret', 'token', 'passphrase'}


def sensitive_path(parts):
    return any(str(part).replace('_', '').lower() in SENSITIVE_LEAVES for part in parts)


def fmt_value(value):
    if isinstance(value, bool):
        return 'enabled' if value else 'disabled'
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def print_item(label, value, *, secret=False, reveal=False):
    if value is None:
        return
    shown = fmt_value(value) if (not secret or reveal) else '<hidden>'
    print(f'  {label:<29} {shown}')


def nested_get(obj, *keys):
    for key in keys:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


def own_node(info):
    nodes = info.get('nodes') or {}
    number = nested_get(info, 'my', 'myNodeNum')
    for node_id, node in nodes.items():
        if isinstance(node, dict) and node.get('num') == number:
            return node_id, node
    return None, {}


def show_essential(info):
    config, module = info['config'], info['module']
    meta, owner = info.get('metadata') or {}, info.get('owner') or {}
    node_id, local = own_node(info)
    print('\nDEVICE')
    for label, value in (
        ('Hardware', meta.get('hwModel')),
        ('Firmware', meta.get('firmwareVersion')),
        ('Node ID', node_id or owner.get('id')),
        ('Long name', owner.get('longName')),
        ('Short name', owner.get('shortName')),
    ):
        print_item(label, value)
    print('\nRADIO / LORA')
    lora = config.get('lora') or {}
    for label, key in (
        ('Region','region'), ('Preset','modemPreset'), ('Frequency slot','channelNum'),
        ('TX power (dBm)','txPower'), ('Hop limit','hopLimit'),
        ('TX enabled','txEnabled'), ('RX boosted gain','sx126xRxBoostedGain')):
        print_item(label, lora.get(key))
    print('\nPOSITION / GNSS')
    pos = config.get('position') or {}
    for label, key in (
        ('GNSS mode','gpsMode'), ('Fixed position','fixedPosition'),
        ('Smart position broadcast','positionBroadcastSmartEnabled'),
        ('Position broadcast (s)','positionBroadcastSecs')):
        print_item(label, pos.get(key))
    print('\nCONNECTIVITY / SETTINGS')
    entries = (
        ('Role','device','role'), ('Rebroadcast mode','device','rebroadcastMode'),
        ('Time zone','device','tzdef'), ('Bluetooth','bluetooth','enabled'),
        ('Wi-Fi','network','wifiEnabled'), ('Power saving','power','isPowerSaving'))
    for label, section, field in entries:
        print_item(label, nested_get(config, section, field))
    print_item('MQTT', nested_get(module,'mqtt','enabled'))
    print_item('Device telemetry', nested_get(module,'telemetry','deviceTelemetryEnabled'))
    print_item('Telemetry interval (s)', nested_get(module,'telemetry','deviceUpdateInterval'))
    print('\nCHANNELS')
    for item in info.get('channels') or []:
        print_item(f'Channel {item["index"]}', item['summary'])
    if not info.get('channels'):
        print_item('Status', 'not available from --info output')
    print('\nRead-only inspection complete. No changes made.')


def show_additional(info):
    meta = info.get('metadata') or {}
    print('\nHARDWARE / FIRMWARE DETAILS')
    for key in ('pioEnv','hwModel','firmwareVersion','firmwareEdition','hasWifi',
                'hasBluetooth','hasEthernet','canShutdown','role','excludedModules'):
        value = meta.get(key)
        if value is None and key in ('pioEnv','firmwareEdition'):
            value = nested_get(info,'my',key)
        print_item(key, value)
    print_item('Reboot count', nested_get(info,'my','rebootCount'))
    local_id, local = own_node(info)
    if local:
        print('\nLOCAL NODE STATUS')
        for key, value in (local.get('deviceMetrics') or {}).items():
            print_item(key, value)
        for key, value in (local.get('position') or {}).items():
            if key in ('latitudeI','longitudeI'):
                continue
            print_item(key, value)
    print('\nADDITIONAL DEVICE SETTINGS')
    for section in ('device','lora','position','power','network','bluetooth','display','security'):
        data = (info['config'].get(section) or {})
        print(f'  [{section}]')
        for key, value in data.items():
            print_item(key, value, secret=sensitive_path((section,key)))
    print('\nADDITIONAL MODULE SETTINGS')
    for section, data in info['module'].items():
        if not isinstance(data,dict):
            continue
        print(f'  [{section}]')
        for key, value in data.items():
            print_item(key, value, secret=sensitive_path((section,key)))
    nodes = info.get('nodes') or {}
    print(f'\nKNOWN NODES ({len(nodes)} including local node)')
    for node_id, node in nodes.items():
        if not isinstance(node,dict):
            continue
        user=node.get('user') or {}
        bits=[node_id, user.get('longName') or 'unnamed']
        if node_id == local_id:
            bits.append('local')
        for key in ('hopsAway','snr','lastHeard'):
            if key in node:
                bits.append(f'{key}={node[key]}')
        print('  ' + ' | '.join(bits))


def iter_secrets(info):
    # Private identity key and password-like fields. Public keys are NOT secrets.
    for root_name in ('config','module'):
        root=info.get(root_name) or {}
        for section, fields in root.items():
            if not isinstance(fields,dict):
                continue
            for field, value in fields.items():
                if sensitive_path((section,field)):
                    yield f'{section}.{field}', value
    for item in info.get('channels') or []:
        if item.get('psk') is not None:
            yield f'channel[{item["index"]}].psk', item['psk']


def show_secrets(info):
    print('\nWARNING: This output contains sensitive data. Do not share or log it.')
    print('SECRETS RETURNED BY DEVICE')
    found = False
    for key,value in iter_secrets(info):
        found = True
        print_item(key, value if value not in ('', [], None) else '<not configured>', secret=True, reveal=True)
    if not found:
        print('  No secrets available in the device response.')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('config',nargs='?',type=Path,default=Path('node.toml'))
    p.add_argument('--port',required=True,help='Node serial port (e.g. /dev/ttyACM0 or COM4)')
    p.add_argument('--apply',action='store_true',help='Apply TOML settings or restore Meshtastic YAML backup')
    p.add_argument('--backup',action='store_true',help='Export current device configuration without applying changes')
    p.add_argument('--verify',action='store_true',help='Show essential current node settings (read-only)')
    p.add_argument('--verify-extra',action='store_true',help='Show settings and extra node details (read-only)')
    p.add_argument('--secrets',action='store_true',help='Show only secrets, or append secrets to --verify/--verify-extra')
    p.add_argument('--yes',action='store_true',help='Skip confirmation; requires --apply')
    p.add_argument('--offline',action='store_true',help='Offline preview without reading the node')
    p.add_argument('--backup-dir',type=Path,default=Path('backups'))
    args=p.parse_args(argv)
    inspecting=args.verify or args.verify_extra or args.secrets
    if args.apply and inspecting: p.error('--apply cannot be combined with read-only inspection')
    if args.backup and (args.apply or inspecting or args.offline):
        p.error('--backup cannot be combined with --apply, --verify, --verify-extra, --secrets or --offline')
    if args.yes and not args.apply: p.error('--yes requires --apply')
    if inspecting and args.offline: p.error('Read-only inspection requires a connection; do not use --offline')
    if args.offline and args.apply: p.error('--offline cannot be used with --apply')
    yaml_restore = args.config.suffix.lower() in ('.yaml', '.yml') and args.apply
    if args.config.suffix.lower() in ('.yaml', '.yml') and not args.apply and not (inspecting or args.backup):
        p.error('YAML restore requires --apply')
    values, warnings = {}, []
    if not (inspecting or args.backup or yaml_restore):
        try:
            with args.config.open('rb') as f: values,warnings=plan(tomllib.load(f))
        except (OSError,ConfigError,tomllib.TOMLDecodeError) as exc:
            print(f'ERROR: {exc}',file=sys.stderr); return 2
    exe=shutil.which('meshtastic')
    print('BRESSIX MESHTASTIC CONFIGURATOR v0.3.5.0')
    if yaml_restore:
        print(f'YAML restore: {args.config} | Port: {args.port}')
    elif not (inspecting or args.backup):
        print(f'Configuration: {args.config} | Port: {args.port} | {len(values)} active fields')
        for w in warnings: print('WARNING:',w)
    elif args.backup:
        print(f'Backup only | Port: {args.port}')
    else:
        print(f'Read-only inspection | Port: {args.port}')
    if args.offline:
        show_commands(exe or 'meshtastic',args.port,cmds(values),values)
        print('OFFLINE DRY-RUN: plan only; node not queried.'); return 0
    if not exe:
        print('ERROR: Meshtastic CLI not found; install python -m pip install "meshtastic[cli]"',file=sys.stderr)
        return 3
    try:
        before=read_info(exe,args.port)
        model=before.get('metadata',{}).get('hwModel','not reported')
        firmware=before.get('metadata',{}).get('firmwareVersion','not reported')
        if not (args.secrets and not (args.verify or args.verify_extra)):
            print(f'Node: {model} | firmware: {firmware}')
        if args.backup:
            fn = export_backup(exe, args.port, before, args.backup_dir)
            print('Sensitive backup created:', fn)
            print('No configuration changes made.')
            return 0
        if yaml_restore:
            data, identity_keys = load_yaml_backup(args.config)
            print(f'YAML configuration ready | identity keys present: {"yes" if identity_keys else "no"}')
            print('WARNING: YAML restore may replace settings, channels and channel PSKs.')
            if not args.yes and not confirm_apply(args.port):
                print('Cancelled.'); return 1
            import_keys = False
            if identity_keys:
                print('WARNING: Importing identity keys can clone a node identity.')
                import_keys = confirm_identity()
                print('Identity keys: ' + ('IMPORT from YAML' if import_keys else 'PRESERVE current device keys'))
            fn = export_backup(exe, args.port, before, args.backup_dir)
            print('Sensitive pre-restore backup created:', fn)
            print('Restoring YAML configuration...', flush=True)
            try:
                configure_yaml(exe, args.port, args.config, data, identity_keys, import_keys)
            except ConfigError:
                print('Pre-restore backup:', fn, file=sys.stderr)
                raise
            print('Meshtastic CLI restore completed (exit code 0).')
            print('No post-write equivalence/persistence check performed.')
            return 0
        if inspecting:
            if args.verify or args.verify_extra:
                show_essential(before)
                if args.verify_extra: show_additional(before)
            if args.secrets: show_secrets(before)
            return 0
        comparison=compare(values,before)
        show_diff(values,comparison)
        delta=build_delta(values,comparison)
        commands=cmds(delta)
        print(f'Planned writes: {len(delta)} field(s) in {len(commands)} command(s)')
        show_commands(exe,args.port,commands,delta)
        if not args.apply:
            print('DRY-RUN: node queried; no changes made. Use --apply to write.'); return 0
        if not delta:
            print('No writes needed; all active fields match the current readout.'); return 0
        if not args.yes and not confirm_apply(args.port):
            print('Cancelled.'); return 1
        fn=export_backup(exe,args.port,before,args.backup_dir)
        print('Sensitive backup created:',fn)
        for n,command in enumerate(commands,1):
            print(f'Applying {n}/{len(commands)}...',flush=True)
            ret=subprocess.run([exe,'--port',args.port,*command],capture_output=True,text=True,check=False)
            if ret.returncode:
                print(f'ERROR: operation {n} failed (exit code {ret.returncode}); configuration may be partially applied.',file=sys.stderr)
                print('Backup:',fn,file=sys.stderr); return 5
        print(f'Commands executed: {len(commands)}/{len(commands)} (CLI exit code = 0).')
        print('No post-write equivalence/persistence check performed.')
        print('Use --verify to inspect current node settings.')
        return 0
    except (OSError,ConfigError,KeyboardInterrupt,EOFError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr); return 6

if __name__=='__main__': raise SystemExit(main())
