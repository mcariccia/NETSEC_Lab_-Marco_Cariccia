import dpkt


def extractFingerprint(ip, tcp):
  if tcp.flags != dpkt.tcp.TH_SYN:
        return None

  mss = None
  wscale = None
  options = []

  for kind, data in dpkt.tcp.parse_opts(tcp.opts):
        options.append(kind)
        if kind == dpkt.tcp.TCP_OPT_MSS:
            mss = int.from_bytes(data, 'big')
        elif kind == dpkt.tcp.TCP_OPT_WSCALE:
             wscale = data[0]

  return (ip.ttl, tcp.win, mss, wscale, tuple(options))


fingerprints = {} 
requests = []  
admin_fingerprint = None

with open('capture-5.pcap', 'rb') as f:
    for ts, pkt in dpkt.pcap.Reader(f):
        eth = dpkt.ethernet.Ethernet(pkt)
        if eth.type != dpkt.ethernet.ETH_TYPE_IP:
            continue

        ip = eth.data
        if isinstance(ip.data, dpkt.tcp.TCP):
            tcp = ip.data
        else:
            continue

        conn_id = (ip.src, tcp.sport, ip.dst, tcp.dport)
        fingerprint = extractFingerprint(ip, tcp)

        if fingerprint is not None:
            fingerprints[conn_id] = fingerprint

        elif len(tcp.data) > 0:
            try:
                request = dpkt.http.Request(tcp.data)
            except(dpkt.NeedData, dpkt.dpkt.UnpackError):
                continue

            current_fingerprint = fingerprints.get(conn_id)
            x_trace = request.headers.get('x-trace')
            requests.append((current_fingerprint, x_trace))

            if request.method == 'POST' and request.uri == '/admin/login':
                admin_fingerprint = current_fingerprint

    flag = {}
    for fingerprint, x_trace in requests:
        if fingerprint == admin_fingerprint and x_trace:
            n_pkt, hex_digits = x_trace.split('-')
            flag[int(n_pkt)] = hex_digits

    token = ''
    for i in sorted(flag):
        token += flag[i]

    print(f"netsec{{{token}}}")