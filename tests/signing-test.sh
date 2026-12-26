# Sourced by installed-system-test.sh. Proves that a PC with the signing rule from build.sh takes
# an update signed with the right key and refuses any other. Uses throwaway keys and a registry
# inside this VM, so nothing is published. The workflow puts the rule itself in signing_rule().
cd /var/tmp
name=ghcr.io/shinchan2636-code/jorix-os-nvidia-open
export COSIGN_PASSWORD=""
command -v cosign >/dev/null || { curl -fsSL -o /usr/local/bin/cosign https://github.com/sigstore/cosign/releases/download/v3.1.5/cosign-linux-amd64; chmod +x /usr/local/bin/cosign; }
cosign version 2>&1 | grep GitVersion | info cosign
cosign generate-key-pair --output-key-prefix good >/dev/null 2>&1
cosign generate-key-pair --output-key-prefix bad >/dev/null 2>&1
check keys-made test -s good.pub -a -s bad.key

# A local copy of the Nvidia version, without signatures, answering to its real name.
mkdir -p /var/tmp/reg
podman run -d --name reg --network host -v /var/tmp/reg:/var/lib/registry:Z docker.io/library/registry:2 2>&1 | tail -1 | info registry
sleep 5
skopeo copy --remove-signatures --preserve-digests --dest-tls-verify=false "docker://$name:latest" docker://localhost:5000/nv:latest 2>&1 | tail -2 | info copy
digest_nv=$(skopeo inspect --tls-verify=false --no-tags --format '{{.Digest}}' docker://localhost:5000/nv:latest)
check local-copy test -n "$digest_nv"

mkdir -p /etc/pki/containers; cp good.pub /etc/pki/containers/jorix-os.pub
signing_rule
check rule-written grep -q sigstoreSigned /etc/containers/policy.json
refused() { timeout 1500 bootc switch "$1" >sw.log 2>&1; local rc=$?; tail -n 3 sw.log | cut -c1-300 | info "$2"; [ $rc != 0 ] && grep -qiE 'signature' sw.log; }

# What is published today has no key signature, so this must be refused.
check refuses-published-without-key refused ghcr.io/shinchan2636-code/jorix-os:testing published

printf '[[registry]]\nprefix="%s"\nlocation="localhost:5000/nv"\ninsecure=true\n' "$name" > /etc/containers/registries.conf.d/zz-test.conf
printf 'docker:\n  localhost:5000:\n    use-sigstore-attachments: true\n' > /etc/containers/registries.d/zz-test.yaml
sign() { cosign sign -y --new-bundle-format=false --use-signing-config=false --tlog-upload=false --allow-insecure-registry --allow-http-registry \
  --sign-container-identity "$name:latest" --key "$1" "localhost:5000/nv@$digest_nv" 2>&1 | tail -2 | info "sign-$1"; }
check refuses-unsigned refused "$name:latest" unsigned
sign bad.key
check refuses-wrong-key refused "$name:latest" wrong-key
sign good.key
timeout 1700 bootc switch "$name:latest" >sw.log 2>&1; rc=$?
tail -n 4 sw.log | cut -c1-300 | info right-key
check accepts-right-key test "$rc" = 0 -a "$(digest staged)" = "$digest_nv"
