import type { BatchStats, ProductAttribute, ProductRecord } from "@/shared/types/product";

function attr(
  value: string | number | null,
  confidence: number,
  source_snippet: string | null,
): ProductAttribute {
  return { value, confidence, source_snippet, needs_review: confidence < 0.85 };
}

const seed: ProductRecord[] = [
  {
    id: "p-1001",
    sku: "SIE-3RT2015-1BB41",
    category: "Contactors & Relays",
    title: "Siemens SIRIUS 3RT2 Power Contactor, 3-Pole, 7A, 24V DC Coil",
    description:
      "3-pole AC-3 power contactor from the SIRIUS 3RT2 range, rated 7 A / 3 kW at 400 V with a 24 V DC coil and screw terminal connection. Suitable for motor switching in industrial control panels.",
    attributes: {
      voltage: attr("24 V DC", 0.94, "Rated control supply voltage Us: 24 V DC, screw terminals."),
      current_rating: attr("7 A", 0.91, "Operational current Ie at AC-3, 400 V: 7 A (3 kW)."),
      dimensions: attr("45 x 58 x 75 mm", 0.88, "Overall dimensions (W x H x D): 45 x 58 x 75 mm"),
      material: attr(
        "Thermoplastic housing",
        0.72,
        "Enclosure: glass-fibre reinforced thermoplastic.",
      ),
      mounting: attr("35 mm DIN rail", 0.96, "Mounting: snap-on onto 35 mm standard DIN rail."),
      weight: attr("0.31 kg", 0.83, "Net weight approx. 310 g."),
      ip_rating: attr(null, 0.21, null),
    },
    certifications: ["IEC 60947-4-1", "UL 508", "CSA C22.2"],
    overall_confidence: 0.91,
    status: "approved",
    created_at: "2026-08-09T09:12:00Z",
  },
  {
    id: "p-1002",
    sku: "ABB-OT63F3",
    category: "Switch Disconnectors",
    title: "ABB OT63F3 Switch Disconnector, 3-Pole, 63A",
    description:
      "Compact three-pole switch disconnector rated 63 A for base or DIN-rail mounting inside distribution assemblies.",
    attributes: {
      voltage: attr("690 V AC", 0.86, "Rated insulation voltage Ui 690 V AC."),
      current_rating: attr("63 A", 0.93, "Rated operational current: 63 A AC-21A."),
      dimensions: attr("76 x 90 x 82 mm", 0.64, "Frame size approx. 76 mm wide."),
      material: attr(null, 0.18, null),
      mounting: attr("Base / DIN rail", 0.79, "Base mounting or DIN rail mounting available."),
      poles: attr(3, 0.97, "Number of poles: 3"),
    },
    certifications: ["IEC 60947-3", "UL 508i"],
    overall_confidence: 0.74,
    status: "needs_review",
    created_at: "2026-08-09T10:04:00Z",
  },
  {
    id: "p-1003",
    sku: "PHX-3044076",
    category: "Terminal Blocks",
    title: "Phoenix Contact UT 2.5 Feed-through Terminal Block, Grey",
    description:
      "Screw-connection feed-through terminal block for 0.14-4 mm² conductors, grey, with CLIPLINE complete accessory compatibility.",
    attributes: {
      voltage: attr("800 V", 0.89, "Nominal voltage: 800 V"),
      current_rating: attr("24 A", 0.9, "Nominal current: 24 A"),
      dimensions: attr("5.2 x 47.5 x 42.5 mm", 0.87, "Width 5.2 mm, height 42.5 mm."),
      material: attr("Polyamide PA 66", 0.92, "Insulating material: PA (polyamide), UL 94 V0."),
      wire_range: attr("0.14 - 4 mm²", 0.95, "Conductor cross section: 0.14 mm² ... 4 mm²"),
      color: attr("Grey", 0.99, "Colour: grey"),
    },
    certifications: ["IEC 60947-7-1", "UL 1059"],
    overall_confidence: 0.92,
    status: "needs_review",
    created_at: "2026-08-09T11:31:00Z",
  },
  {
    id: "p-1004",
    sku: "SCH-XB4BA31",
    category: "Push Buttons",
    title: "Schneider Harmony XB4 Flush Push Button, Green, 22mm",
    description:
      "Flush green push button head with spring return and one NO contact block, 22 mm chrome-plated metal bezel.",
    attributes: {
      voltage: attr("240 V AC", 0.58, "Contact block rated at up to 240 V."),
      dimensions: attr("22 mm mounting hole", 0.81, "For 22 mm diameter panel cut-out."),
      material: attr("Chrome-plated metal", 0.77, "Bezel: chromium plated metal."),
      contact_config: attr("1 NO", 0.88, "Contacts composition: 1 NO"),
      ip_rating: attr("IP66", 0.85, "Degree of protection: IP66 / IP67 front face."),
      material_finish: attr(null, 0.12, null),
    },
    certifications: ["IEC 60947-5-1"],
    overall_confidence: 0.68,
    status: "needs_review",
    created_at: "2026-08-10T08:22:00Z",
  },
  {
    id: "p-1005",
    sku: "WEG-CWB25-11",
    category: "Contactors & Relays",
    title: "WEG CWB25 Mini Contactor, 25A, 1NO+1NC Auxiliary",
    description:
      "Compact mini contactor rated 25 A AC-1 with integrated 1NO + 1NC auxiliary contacts for compact panel builds.",
    attributes: {
      voltage: attr("220-240 V AC", 0.47, "Coil voltage code B: 24V? See ordering table."),
      current_rating: attr("25 A", 0.83, "AC-1 rated current: 25 A"),
      dimensions: attr(null, 0.09, null),
      material: attr(null, 0.15, null),
      mounting: attr("35 mm DIN rail", 0.71, "Mounting on 35 mm rail or by screws."),
    },
    certifications: ["IEC 60947"],
    overall_confidence: 0.52,
    status: "needs_review",
    created_at: "2026-08-10T09:47:00Z",
  },
  {
    id: "p-1006",
    sku: "OMR-E3Z-D62",
    category: "Sensors",
    title: "Omron E3Z-D62 Photoelectric Sensor, Diffuse, PNP, 1m Cable",
    description:
      "Compact diffuse-reflective photoelectric sensor with 1 m sensing distance, PNP output and pre-wired 2 m cable.",
    attributes: {
      voltage: attr("12-24 V DC", 0.96, "Supply voltage: 12 to 24 VDC ±10%"),
      sensing_distance: attr("1000 mm", 0.94, "Sensing distance: 1 m (diffuse-reflective)."),
      dimensions: attr("10.8 x 31 x 20 mm", 0.9, "Housing dimensions 10.8 × 31 × 20 mm."),
      material: attr("PBT housing", 0.86, "Case material: PBT, lens PMMA."),
      output_type: attr("PNP", 0.97, "Control output: PNP open collector."),
      ip_rating: attr("IP67", 0.93, "Protective structure: IEC IP67"),
    },
    certifications: ["CE", "UL", "RoHS"],
    overall_confidence: 0.94,
    status: "approved",
    created_at: "2026-08-10T10:15:00Z",
  },
  {
    id: "p-1007",
    sku: "EAT-M22-K10",
    category: "Push Buttons",
    title: "Eaton M22-K10 Contact Element, 1 NO, Screw Terminal",
    description: "Single normally-open contact element for M22 command devices, screw terminals.",
    attributes: {
      voltage: attr("400 V AC", 0.8, "Rated operational voltage 400 V AC."),
      contact_config: attr("1 NO", 0.95, "Contacts: 1 make contact (NO)"),
      material: attr(null, 0.2, null),
      dimensions: attr("14 x 22 x 30 mm", 0.62, "Approximate body size 14 × 22 × 30 mm."),
    },
    certifications: ["IEC 60947-5-1", "UL"],
    overall_confidence: 0.79,
    status: "needs_review",
    created_at: "2026-08-10T11:02:00Z",
  },
  {
    id: "p-1008",
    sku: "RIT-AE1050",
    category: "Enclosures",
    title: "Rittal AE 1050 Compact Enclosure, Sheet Steel, 380x380x210",
    description:
      "Wall-mounted compact enclosure in sheet steel with mounting plate, RAL 7035 powder coating.",
    attributes: {
      dimensions: attr("380 x 380 x 210 mm", 0.98, "W: 380 mm, H: 380 mm, D: 210 mm"),
      material: attr("Sheet steel, RAL 7035", 0.93, "Sheet steel, powder-coated RAL 7035."),
      ip_rating: attr("IP66", 0.91, "Protection category IP 66 to IEC 60 529."),
      weight: attr("11.5 kg", 0.84, "Weight approx 11.5 kg incl. mounting plate."),
      voltage: attr(null, 0.05, null),
    },
    certifications: ["IEC 60529", "UL 50E", "NEMA 4"],
    overall_confidence: 0.88,
    status: "processing",
    created_at: "2026-08-10T12:40:00Z",
  },
];

let store: ProductRecord[] = seed.map((p) => ({ ...p }));

export const mockDb = {
  list(): ProductRecord[] {
    return store.map((p) => ({ ...p }));
  },
  get(id: string): ProductRecord | undefined {
    const found = store.find((p) => p.id === id);
    return found ? { ...found } : undefined;
  },
  update(id: string, patch: Partial<ProductRecord>): ProductRecord {
    store = store.map((p) => (p.id === id ? { ...p, ...patch } : p));
    const next = store.find((p) => p.id === id);
    if (!next) throw new Error(`Unknown product ${id}`);
    return { ...next };
  },
  updateField(id: string, field: string, value: string | number | null): ProductRecord {
    const product = store.find((p) => p.id === id);
    if (!product) throw new Error(`Unknown product ${id}`);
    const existing = product.attributes[field];
    return mockDb.update(id, {
      attributes: {
        ...product.attributes,
        [field]: {
          value,
          confidence: 1,
          source_snippet: existing?.source_snippet ?? null,
          needs_review: false,
        },
      },
    });
  },
  addBatch(count: number): void {
    const now = new Date().toISOString();
    const created: ProductRecord[] = Array.from({ length: count }, (_, i) => ({
      id: `p-${2000 + store.length + i}`,
      sku: `NEW-${String(1000 + store.length + i)}`,
      category: "Uncategorised",
      title: "Awaiting enrichment",
      description: "",
      attributes: {},
      certifications: [],
      overall_confidence: 0,
      status: "processing" as const,
      created_at: now,
    }));
    store = [...created, ...store];
  },
};

export function mockStats(): BatchStats {
  const all = mockDb.list();
  const notFound = all.reduce(
    (sum, p) => sum + Object.values(p.attributes).filter((a) => a.value === null).length,
    0,
  );
  const totalAttrs = all.reduce((sum, p) => sum + Object.keys(p.attributes).length, 0) || 1;
  return {
    total_processed: all.length,
    average_confidence: all.reduce((s, p) => s + p.overall_confidence, 0) / (all.length || 1),
    approved_count: all.filter((p) => p.status === "approved").length,
    needs_review_count: all.filter((p) => p.status === "needs_review").length,
    not_found_count: Math.round((notFound / totalAttrs) * all.length),
    accuracy_vs_ground_truth: 0.883,
  };
}
