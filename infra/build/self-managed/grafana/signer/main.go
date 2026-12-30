package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"time"

	"github.com/ProtonMail/go-crypto/openpgp"
	"github.com/ProtonMail/go-crypto/openpgp/armor"
	"github.com/ProtonMail/go-crypto/openpgp/clearsign"
	"github.com/ProtonMail/go-crypto/openpgp/packet"
)

type Policy struct {
	Authority     string `json:"authority"`
	AuthorityName string `json:"authority_name"`
	Plugins       map[string]struct {
		Version string            `json:"version"`
		Files   map[string]string `json:"files"`
	} `json:"plugins"`
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}

func main() {
	if len(os.Args) != 3 {
		panic("expected policy and output directory")
	}

	raw, err := os.ReadFile(os.Args[1])
	check(err)

	var p Policy
	check(json.Unmarshal(raw, &p))

	if len(p.Plugins) != 14 ||
		p.Authority != "resilience-sim-sec004" ||
		p.AuthorityName != "Enterprise Resilience Simulation Program" {
		panic("unexpected policy")
	}

	total := 0
	for _, plugin := range p.Plugins {
		total += len(plugin.Files)
	}
	if total != 970 {
		panic("unexpected file inventory")
	}

	config := &packet.Config{RSABits: 3072}

	entity, err := openpgp.NewEntity(
		p.AuthorityName,
		"SEC-004 immutable candidate",
		"",
		config,
	)
	check(err)

	keyID := fmt.Sprintf("%016X", entity.PrimaryKey.KeyId)
	fingerprint := fmt.Sprintf("%X", entity.PrimaryKey.Fingerprint)

	var public bytes.Buffer

	writer, err := armor.Encode(
		&public, openpgp.PublicKeyType, nil,
	)
	check(err)
	check(entity.Serialize(writer))
	check(writer.Close())

	ring, err := openpgp.ReadArmoredKeyRing(
		bytes.NewReader(public.Bytes()),
	)
	check(err)

	ids := make([]string, 0, len(p.Plugins))
	for id := range p.Plugins {
		ids = append(ids, id)
	}
	sort.Strings(ids)

	manifests := make(map[string]string)
	payloads := make(map[string]string)

	timestamp := time.Now().UTC().UnixMilli()

	for _, id := range ids {
		plugin := p.Plugins[id]

		manifest := map[string]any{
			"plugin":          id,
			"version":         plugin.Version,
			"keyId":           keyID,
			"time":            timestamp,
			"files":           plugin.Files,
			"manifestVersion": "2.0.0",
			"signatureType":   "private",
			"signedByOrg":     p.Authority,
			"signedByOrgName": p.AuthorityName,
			"rootUrls": []string{
				"http://localhost:3000/",
				"http://127.0.0.1:3000/",
			},
		}

		payload, err := json.MarshalIndent(manifest, "", "  ")
		check(err)

		var signed bytes.Buffer

		encoder, err := clearsign.Encode(
			&signed, entity.PrivateKey, config,
		)
		check(err)

		_, err = encoder.Write(append(payload, '\n'))
		check(err)
		check(encoder.Close())

		block, rest := clearsign.Decode(signed.Bytes())

		if block == nil || len(bytes.TrimSpace(rest)) != 0 {
			panic("invalid signed manifest")
		}

		_, err = openpgp.CheckDetachedSignature(
			ring,
			bytes.NewReader(block.Bytes),
			block.ArmoredSignature.Body,
			config,
		)
		check(err)

		// Verify that modifying the signed bytes fails.
		tampered := append([]byte(nil), block.Bytes...)
		tampered[0] ^= 1

		negative, _ := clearsign.Decode(signed.Bytes())

		_, err = openpgp.CheckDetachedSignature(
			ring,
			bytes.NewReader(tampered),
			negative.ArmoredSignature.Body,
			config,
		)

		if err == nil {
			panic("tampered signature accepted")
		}

		manifests[id] = fmt.Sprintf(
			"%x", sha256.Sum256(signed.Bytes()),
		)
		payloads[id] = fmt.Sprintf(
			"%x", sha256.Sum256(block.Plaintext),
		)

		path := filepath.Join(os.Args[2], id+".manifest")
		check(os.WriteFile(path, signed.Bytes(), 0644))

		fmt.Printf(
			"PASS: %s | files=%d | signature verified | tamper rejected\n",
			id, len(plugin.Files),
		)
	}

	check(os.WriteFile(
		filepath.Join(os.Args[2], "public-key.asc"),
		public.Bytes(), 0644,
	))

	evidence := map[string]any{
		"key_id":                keyID,
		"fingerprint":           fingerprint,
		"algorithm":             "RSA-3072",
		"private_key_persisted": false,
		"manifest_sha256":       manifests,
		"payload_sha256":        payloads,
		"timestamp":             timestamp,
	}

	data, err := json.MarshalIndent(evidence, "", "  ")
	check(err)

	check(os.WriteFile(
		filepath.Join(os.Args[2], "signing-evidence.json"),
		append(data, '\n'), 0644,
	))

	fmt.Println("Signed manifests:", len(manifests))
	fmt.Println("Public key fingerprint:", fingerprint)
	fmt.Println("Persistent private keys: NONE")
}
