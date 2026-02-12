// WebRTC Control
// Modes: disabled, basic_alter, sdp_munge
// Requires: seed_manager.js to be loaded first
(function() {
    'use strict';

    const config = window.__sb_config || {};
    const rng = window.__sb_rng;

    // WebRTC mode: 'disabled', 'basic_alter', 'sdp_munge', 'real' (passthrough)
    const mode = config.webrtc_mode || 'basic_alter';

    if (!rng) {
        console.warn('[SuperBrowser] WebRTC control: RNG not initialized');
        return;
    }

    // If mode is 'real', do nothing (passthrough)
    if (mode === 'real') {
        return;
    }

    // Store originals
    const OriginalRTCPeerConnection = window.RTCPeerConnection || window.webkitRTCPeerConnection || window.mozRTCPeerConnection;

    if (!OriginalRTCPeerConnection) {
        return;
    }

    // Mode: disabled - completely disable WebRTC
    if (mode === 'disabled') {
        // Remove RTCPeerConnection entirely
        delete window.RTCPeerConnection;
        delete window.webkitRTCPeerConnection;
        delete window.mozRTCPeerConnection;

        // Also remove related APIs
        if (navigator.mediaDevices) {
            delete navigator.mediaDevices.getUserMedia;
        }

        window.__sb_webrtc_disabled = true;
        return;
    }

    // Fake public IP for WebRTC leak protection
    const fakePublicIP = config.webrtc_public_ip || null;
    const fakeLocalIP = config.webrtc_local_ip || '192.168.1.' + rng.randomInt(2, 254);

    // Block public IPs by default in basic_alter mode when no fake IP is configured
    const blockPublicIPs = config.webrtc_block_public_ips !== false && !fakePublicIP;

    // Check if an IP is private/local
    function isPrivateIP(ip) {
        return ip.match(/^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[0-1])\.|127\.|0\.0\.0\.0|::1|fe80:|fc00:|fd00:)/i);
    }

    // Check if a candidate contains a public IP that should be blocked
    function containsPublicIP(candidateStr) {
        const ipMatch = candidateStr.match(/(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})/);
        if (ipMatch) {
            return !isPrivateIP(ipMatch[1]);
        }
        // Check for IPv6 public addresses
        const ipv6Match = candidateStr.match(/([0-9a-fA-F:]+:[0-9a-fA-F:]+)/);
        if (ipv6Match && !isPrivateIP(ipv6Match[1])) {
            return true;
        }
        return false;
    }

    // SDP manipulation functions
    function mungeLocalIP(sdp) {
        // Replace local IPs in SDP with fake ones
        // Match patterns like 192.168.x.x, 10.x.x.x, 172.16-31.x.x
        return sdp.replace(
            /(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})/g,
            function(ip) {
                // Check if it's a private IP
                if (isPrivateIP(ip)) {
                    return fakeLocalIP;
                }
                // Replace public IPs if configured
                if (fakePublicIP) {
                    return fakePublicIP;
                }
                // Block public IPs by returning a null route IP
                if (blockPublicIPs) {
                    return '0.0.0.0';
                }
                return ip;
            }
        );
    }

    function mungeSDP(sdp) {
        let munged = sdp;

        // For basic_alter mode, also process SDP to prevent leaks
        if (mode === 'basic_alter' || mode === 'sdp_munge') {
            // Remove all candidate lines (aggressive mode)
            if (config.webrtc_remove_candidates) {
                munged = munged.replace(/a=candidate:.+\r?\n/g, '');
            } else if (blockPublicIPs) {
                // Remove candidate lines containing public IPs
                munged = munged.replace(/a=candidate:.+\r?\n/g, function(line) {
                    if (containsPublicIP(line)) {
                        return '';  // Remove the line
                    }
                    return mungeLocalIP(line);  // Munge private IPs
                });
            } else {
                // Just munge IPs
                munged = mungeLocalIP(munged);
            }
        }

        // Remove ICE-specific lines if configured
        if (config.webrtc_remove_ice) {
            munged = munged.replace(/a=ice-ufrag:.+\r?\n/g, '');
            munged = munged.replace(/a=ice-pwd:.+\r?\n/g, '');
        }

        return munged;
    }

    // Create wrapped RTCPeerConnection
    function WrappedRTCPeerConnection(configuration, constraints) {
        // Modify ICE servers if needed
        if (configuration && configuration.iceServers && config.webrtc_no_stun) {
            // Remove STUN/TURN servers
            configuration.iceServers = configuration.iceServers.filter(function(server) {
                const urls = server.urls || server.url;
                if (Array.isArray(urls)) {
                    return !urls.some(u => u.startsWith('stun:') || u.startsWith('turn:'));
                }
                return !urls.startsWith('stun:') && !urls.startsWith('turn:');
            });
        }

        // Create the real connection
        const pc = new OriginalRTCPeerConnection(configuration, constraints);

        // Wrap createOffer
        const originalCreateOffer = pc.createOffer.bind(pc);
        pc.createOffer = function(options) {
            return originalCreateOffer(options).then(function(offer) {
                offer.sdp = mungeSDP(offer.sdp);
                return offer;
            });
        };

        // Wrap createAnswer
        const originalCreateAnswer = pc.createAnswer.bind(pc);
        pc.createAnswer = function(options) {
            return originalCreateAnswer(options).then(function(answer) {
                answer.sdp = mungeSDP(answer.sdp);
                return answer;
            });
        };

        // Wrap setLocalDescription
        const originalSetLocalDescription = pc.setLocalDescription.bind(pc);
        pc.setLocalDescription = function(description) {
            if (description && description.sdp) {
                description = {
                    type: description.type,
                    sdp: mungeSDP(description.sdp)
                };
            }
            return originalSetLocalDescription(description);
        };

        // Intercept ICE candidates
        if (mode === 'basic_alter' || mode === 'sdp_munge') {
            const originalAddEventListener = pc.addEventListener.bind(pc);

            pc.addEventListener = function(type, listener, options) {
                if (type === 'icecandidate') {
                    const wrappedListener = function(event) {
                        if (event.candidate && event.candidate.candidate) {
                            // Create a modified candidate
                            const candidateStr = event.candidate.candidate;

                            // Skip if we're removing candidates
                            if (config.webrtc_remove_candidates) {
                                // Don't fire the event
                                return;
                            }

                            // Block candidates containing public IPs when protection is enabled
                            if (blockPublicIPs && containsPublicIP(candidateStr)) {
                                // Don't fire the event - this prevents public IP leak
                                return;
                            }

                            // Modify the IP in the candidate
                            const modifiedCandidate = mungeLocalIP(candidateStr);

                            // Create a new event with modified candidate
                            const modifiedEvent = {
                                candidate: {
                                    candidate: modifiedCandidate,
                                    sdpMid: event.candidate.sdpMid,
                                    sdpMLineIndex: event.candidate.sdpMLineIndex,
                                    usernameFragment: event.candidate.usernameFragment
                                },
                                target: event.target,
                                type: event.type
                            };

                            listener.call(this, modifiedEvent);
                        } else {
                            listener.call(this, event);
                        }
                    };

                    return originalAddEventListener(type, wrappedListener, options);
                }

                return originalAddEventListener(type, listener, options);
            };

            // Also handle onicecandidate property
            let iceCandidateHandler = null;
            Object.defineProperty(pc, 'onicecandidate', {
                get: function() { return iceCandidateHandler; },
                set: function(handler) {
                    if (handler) {
                        iceCandidateHandler = function(event) {
                            if (event.candidate && event.candidate.candidate) {
                                if (config.webrtc_remove_candidates) {
                                    return;
                                }
                                // Block candidates containing public IPs when protection is enabled
                                if (blockPublicIPs && containsPublicIP(event.candidate.candidate)) {
                                    return;
                                }
                                const modifiedCandidate = mungeLocalIP(event.candidate.candidate);
                                const modifiedEvent = {
                                    candidate: {
                                        candidate: modifiedCandidate,
                                        sdpMid: event.candidate.sdpMid,
                                        sdpMLineIndex: event.candidate.sdpMLineIndex,
                                        usernameFragment: event.candidate.usernameFragment
                                    },
                                    target: event.target,
                                    type: event.type
                                };
                                handler.call(pc, modifiedEvent);
                            } else {
                                handler.call(pc, event);
                            }
                        };
                        originalAddEventListener('icecandidate', iceCandidateHandler);
                    } else {
                        iceCandidateHandler = null;
                    }
                }
            });
        }

        return pc;
    }

    // Copy static methods and properties
    WrappedRTCPeerConnection.generateCertificate = OriginalRTCPeerConnection.generateCertificate;

    // Replace global RTCPeerConnection
    window.RTCPeerConnection = WrappedRTCPeerConnection;

    if (window.webkitRTCPeerConnection) {
        window.webkitRTCPeerConnection = WrappedRTCPeerConnection;
    }

    if (window.mozRTCPeerConnection) {
        window.mozRTCPeerConnection = WrappedRTCPeerConnection;
    }

    window.__sb_webrtc_mode = mode;
    window.__sb_webrtc_controlled = true;
})();
