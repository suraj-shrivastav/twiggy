// Generated from backend/contracts/openapi.json by npm run generate.
"use strict";
export const eventValid = validate21;
const schema32 = {
  description: "One server-sent event. The type decides the payload.",
  discriminator: {
    mapping: {
      cart_updated: "#/components/schemas/CartUpdatedEvent",
      done: "#/components/schemas/DoneEvent",
      error: "#/components/schemas/StreamErrorEvent",
      order_updated: "#/components/schemas/OrderUpdatedEvent",
      recommendations: "#/components/schemas/RecommendationsEvent",
      replacement_required: "#/components/schemas/ReplacementRequiredEvent",
      review_required: "#/components/schemas/ReviewRequiredEvent",
      text_delta: "#/components/schemas/TextDeltaEvent",
      tool_finished: "#/components/schemas/ToolFinishedEvent",
      tool_started: "#/components/schemas/ToolStartedEvent",
    },
    propertyName: "type",
  },
  oneOf: [
    { $ref: "#/components/schemas/TextDeltaEvent" },
    { $ref: "#/components/schemas/ToolStartedEvent" },
    { $ref: "#/components/schemas/ToolFinishedEvent" },
    { $ref: "#/components/schemas/RecommendationsEvent" },
    { $ref: "#/components/schemas/CartUpdatedEvent" },
    { $ref: "#/components/schemas/ReviewRequiredEvent" },
    { $ref: "#/components/schemas/OrderUpdatedEvent" },
    { $ref: "#/components/schemas/ReplacementRequiredEvent" },
    { $ref: "#/components/schemas/StreamErrorEvent" },
    { $ref: "#/components/schemas/DoneEvent" },
  ],
  title: "StreamEvent",
};
const schema33 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/TextDelta" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "text_delta", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "TextDeltaEvent",
  type: "object",
};
const schema34 = {
  additionalProperties: false,
  properties: { text: { title: "Text", type: "string" } },
  required: ["text"],
  title: "TextDelta",
  type: "object",
};
function validate22(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate22.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate22.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate22.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate22.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              let data1 = data.payload;
              const _errs4 = errors;
              const _errs5 = errors;
              if (errors === _errs5) {
                if (
                  data1 &&
                  typeof data1 == "object" &&
                  !Array.isArray(data1)
                ) {
                  let missing1;
                  if (data1.text === undefined && (missing1 = "text")) {
                    validate22.errors = [
                      {
                        instancePath: instancePath + "/payload",
                        schemaPath: "#/components/schemas/TextDelta/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      },
                    ];
                    return false;
                  } else {
                    const _errs7 = errors;
                    for (const key1 in data1) {
                      if (!(key1 === "text")) {
                        validate22.errors = [
                          {
                            instancePath: instancePath + "/payload",
                            schemaPath:
                              "#/components/schemas/TextDelta/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          },
                        ];
                        return false;
                        break;
                      }
                    }
                    if (_errs7 === errors) {
                      if (data1.text !== undefined) {
                        if (typeof data1.text !== "string") {
                          validate22.errors = [
                            {
                              instancePath: instancePath + "/payload/text",
                              schemaPath:
                                "#/components/schemas/TextDelta/properties/text/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            },
                          ];
                          return false;
                        }
                      }
                    }
                  }
                } else {
                  validate22.errors = [
                    {
                      instancePath: instancePath + "/payload",
                      schemaPath: "#/components/schemas/TextDelta/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    },
                  ];
                  return false;
                }
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data3 = data.seq;
                const _errs10 = errors;
                if (!(
                  typeof data3 == "number" &&
                  !(data3 % 1) &&
                  !isNaN(data3)
                )) {
                  validate22.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs10) {
                  if (typeof data3 == "number") {
                    if (data3 < 1 || isNaN(data3)) {
                      validate22.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs10 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs12 = errors;
                  if (errors === _errs12) {
                    if (errors === _errs12) {
                      if (!(typeof data.turn_id === "string")) {
                        validate22.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs12 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data5 = data.type;
                    const _errs14 = errors;
                    if (typeof data5 !== "string") {
                      validate22.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("text_delta" !== data5) {
                      validate22.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "text_delta" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs14 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate22.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate22.errors = vErrors;
  return errors === 0;
}
validate22.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema35 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/ToolStarted" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "tool_started", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "ToolStartedEvent",
  type: "object",
};
const schema36 = {
  additionalProperties: false,
  properties: {
    call_id: { title: "Call Id", type: "string" },
    label: { title: "Label", type: "string" },
  },
  required: ["call_id", "label"],
  title: "ToolStarted",
  type: "object",
};
function validate24(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate24.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate24.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate24.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate24.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              let data1 = data.payload;
              const _errs4 = errors;
              const _errs5 = errors;
              if (errors === _errs5) {
                if (
                  data1 &&
                  typeof data1 == "object" &&
                  !Array.isArray(data1)
                ) {
                  let missing1;
                  if (
                    (data1.call_id === undefined && (missing1 = "call_id")) ||
                    (data1.label === undefined && (missing1 = "label"))
                  ) {
                    validate24.errors = [
                      {
                        instancePath: instancePath + "/payload",
                        schemaPath: "#/components/schemas/ToolStarted/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      },
                    ];
                    return false;
                  } else {
                    const _errs7 = errors;
                    for (const key1 in data1) {
                      if (!(key1 === "call_id" || key1 === "label")) {
                        validate24.errors = [
                          {
                            instancePath: instancePath + "/payload",
                            schemaPath:
                              "#/components/schemas/ToolStarted/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          },
                        ];
                        return false;
                        break;
                      }
                    }
                    if (_errs7 === errors) {
                      if (data1.call_id !== undefined) {
                        const _errs8 = errors;
                        if (typeof data1.call_id !== "string") {
                          validate24.errors = [
                            {
                              instancePath: instancePath + "/payload/call_id",
                              schemaPath:
                                "#/components/schemas/ToolStarted/properties/call_id/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            },
                          ];
                          return false;
                        }
                        var valid2 = _errs8 === errors;
                      } else {
                        var valid2 = true;
                      }
                      if (valid2) {
                        if (data1.label !== undefined) {
                          const _errs10 = errors;
                          if (typeof data1.label !== "string") {
                            validate24.errors = [
                              {
                                instancePath: instancePath + "/payload/label",
                                schemaPath:
                                  "#/components/schemas/ToolStarted/properties/label/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          var valid2 = _errs10 === errors;
                        } else {
                          var valid2 = true;
                        }
                      }
                    }
                  }
                } else {
                  validate24.errors = [
                    {
                      instancePath: instancePath + "/payload",
                      schemaPath: "#/components/schemas/ToolStarted/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    },
                  ];
                  return false;
                }
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data4 = data.seq;
                const _errs12 = errors;
                if (!(
                  typeof data4 == "number" &&
                  !(data4 % 1) &&
                  !isNaN(data4)
                )) {
                  validate24.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs12) {
                  if (typeof data4 == "number") {
                    if (data4 < 1 || isNaN(data4)) {
                      validate24.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs12 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs14 = errors;
                  if (errors === _errs14) {
                    if (errors === _errs14) {
                      if (!(typeof data.turn_id === "string")) {
                        validate24.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs14 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data6 = data.type;
                    const _errs16 = errors;
                    if (typeof data6 !== "string") {
                      validate24.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("tool_started" !== data6) {
                      validate24.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "tool_started" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs16 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate24.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate24.errors = vErrors;
  return errors === 0;
}
validate24.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema37 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/ToolFinished" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "tool_finished", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "ToolFinishedEvent",
  type: "object",
};
const schema38 = {
  additionalProperties: false,
  properties: {
    call_id: { title: "Call Id", type: "string" },
    label: { title: "Label", type: "string" },
    outcome: { enum: ["success", "failed"], title: "Outcome", type: "string" },
  },
  required: ["call_id", "label", "outcome"],
  title: "ToolFinished",
  type: "object",
};
function validate26(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate26.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate26.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate26.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate26.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              let data1 = data.payload;
              const _errs4 = errors;
              const _errs5 = errors;
              if (errors === _errs5) {
                if (
                  data1 &&
                  typeof data1 == "object" &&
                  !Array.isArray(data1)
                ) {
                  let missing1;
                  if (
                    (data1.call_id === undefined && (missing1 = "call_id")) ||
                    (data1.label === undefined && (missing1 = "label")) ||
                    (data1.outcome === undefined && (missing1 = "outcome"))
                  ) {
                    validate26.errors = [
                      {
                        instancePath: instancePath + "/payload",
                        schemaPath:
                          "#/components/schemas/ToolFinished/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      },
                    ];
                    return false;
                  } else {
                    const _errs7 = errors;
                    for (const key1 in data1) {
                      if (!(
                        key1 === "call_id" ||
                        key1 === "label" ||
                        key1 === "outcome"
                      )) {
                        validate26.errors = [
                          {
                            instancePath: instancePath + "/payload",
                            schemaPath:
                              "#/components/schemas/ToolFinished/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          },
                        ];
                        return false;
                        break;
                      }
                    }
                    if (_errs7 === errors) {
                      if (data1.call_id !== undefined) {
                        const _errs8 = errors;
                        if (typeof data1.call_id !== "string") {
                          validate26.errors = [
                            {
                              instancePath: instancePath + "/payload/call_id",
                              schemaPath:
                                "#/components/schemas/ToolFinished/properties/call_id/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            },
                          ];
                          return false;
                        }
                        var valid2 = _errs8 === errors;
                      } else {
                        var valid2 = true;
                      }
                      if (valid2) {
                        if (data1.label !== undefined) {
                          const _errs10 = errors;
                          if (typeof data1.label !== "string") {
                            validate26.errors = [
                              {
                                instancePath: instancePath + "/payload/label",
                                schemaPath:
                                  "#/components/schemas/ToolFinished/properties/label/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          var valid2 = _errs10 === errors;
                        } else {
                          var valid2 = true;
                        }
                        if (valid2) {
                          if (data1.outcome !== undefined) {
                            let data4 = data1.outcome;
                            const _errs12 = errors;
                            if (typeof data4 !== "string") {
                              validate26.errors = [
                                {
                                  instancePath:
                                    instancePath + "/payload/outcome",
                                  schemaPath:
                                    "#/components/schemas/ToolFinished/properties/outcome/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                },
                              ];
                              return false;
                            }
                            if (!(data4 === "success" || data4 === "failed")) {
                              validate26.errors = [
                                {
                                  instancePath:
                                    instancePath + "/payload/outcome",
                                  schemaPath:
                                    "#/components/schemas/ToolFinished/properties/outcome/enum",
                                  keyword: "enum",
                                  params: {
                                    allowedValues:
                                      schema38.properties.outcome.enum,
                                  },
                                  message:
                                    "must be equal to one of the allowed values",
                                },
                              ];
                              return false;
                            }
                            var valid2 = _errs12 === errors;
                          } else {
                            var valid2 = true;
                          }
                        }
                      }
                    }
                  }
                } else {
                  validate26.errors = [
                    {
                      instancePath: instancePath + "/payload",
                      schemaPath: "#/components/schemas/ToolFinished/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    },
                  ];
                  return false;
                }
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data5 = data.seq;
                const _errs14 = errors;
                if (!(
                  typeof data5 == "number" &&
                  !(data5 % 1) &&
                  !isNaN(data5)
                )) {
                  validate26.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs14) {
                  if (typeof data5 == "number") {
                    if (data5 < 1 || isNaN(data5)) {
                      validate26.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs14 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs16 = errors;
                  if (errors === _errs16) {
                    if (errors === _errs16) {
                      if (!(typeof data.turn_id === "string")) {
                        validate26.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs16 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data7 = data.type;
                    const _errs18 = errors;
                    if (typeof data7 !== "string") {
                      validate26.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("tool_finished" !== data7) {
                      validate26.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "tool_finished" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs18 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate26.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate26.errors = vErrors;
  return errors === 0;
}
validate26.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema39 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/Recommendations" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "recommendations", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "RecommendationsEvent",
  type: "object",
};
const schema40 = {
  additionalProperties: false,
  properties: {
    cards: {
      items: { $ref: "#/components/schemas/Recommendation" },
      title: "Cards",
      type: "array",
    },
    recommendation_id: { title: "Recommendation Id", type: "string" },
  },
  required: ["recommendation_id", "cards"],
  title: "Recommendations",
  type: "object",
};
const schema41 = {
  additionalProperties: false,
  properties: {
    dish: { $ref: "#/components/schemas/Dish" },
    rank: { title: "Rank", type: "integer" },
    reason: { title: "Reason", type: "string" },
    restaurant: { $ref: "#/components/schemas/Restaurant" },
  },
  required: ["restaurant", "dish", "rank", "reason"],
  title: "Recommendation",
  type: "object",
};
const schema42 = {
  additionalProperties: false,
  properties: {
    allergens: {
      anyOf: [
        { items: { $ref: "#/components/schemas/Allergen" }, type: "array" },
        { type: "null" },
      ],
      title: "Allergens",
    },
    availability: { $ref: "#/components/schemas/Availability" },
    dish_id: { title: "Dish Id", type: "string" },
    eta_minutes: {
      anyOf: [{ type: "integer" }, { type: "null" }],
      title: "Eta Minutes",
    },
    jain_friendly: {
      anyOf: [{ type: "boolean" }, { type: "null" }],
      title: "Jain Friendly",
    },
    name: { title: "Name", type: "string" },
    prep_minutes: {
      anyOf: [{ type: "integer" }, { type: "null" }],
      title: "Prep Minutes",
    },
    price_paise: { title: "Price Paise", type: "integer" },
    spice_level: {
      anyOf: [{ type: "integer" }, { type: "null" }],
      title: "Spice Level",
    },
    veg_type: {
      anyOf: [{ $ref: "#/components/schemas/VegType" }, { type: "null" }],
    },
  },
  required: [
    "dish_id",
    "name",
    "veg_type",
    "jain_friendly",
    "spice_level",
    "allergens",
    "price_paise",
    "prep_minutes",
    "eta_minutes",
    "availability",
  ],
  title: "Dish",
  type: "object",
};
const schema43 = {
  enum: ["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"],
  title: "Allergen",
  type: "string",
};
const schema44 = {
  enum: ["AVAILABLE", "UNAVAILABLE", "RESTRICTED"],
  title: "Availability",
  type: "string",
};
const schema45 = {
  enum: ["veg", "egg", "nonveg"],
  title: "VegType",
  type: "string",
};
const func1 = Object.prototype.hasOwnProperty;
function validate31(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate31.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.dish_id === undefined && (missing0 = "dish_id")) ||
        (data.name === undefined && (missing0 = "name")) ||
        (data.veg_type === undefined && (missing0 = "veg_type")) ||
        (data.jain_friendly === undefined && (missing0 = "jain_friendly")) ||
        (data.spice_level === undefined && (missing0 = "spice_level")) ||
        (data.allergens === undefined && (missing0 = "allergens")) ||
        (data.price_paise === undefined && (missing0 = "price_paise")) ||
        (data.prep_minutes === undefined && (missing0 = "prep_minutes")) ||
        (data.eta_minutes === undefined && (missing0 = "eta_minutes")) ||
        (data.availability === undefined && (missing0 = "availability"))
      ) {
        validate31.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!func1.call(schema42.properties, key0)) {
            validate31.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.allergens !== undefined) {
            let data0 = data.allergens;
            const _errs2 = errors;
            const _errs3 = errors;
            let valid1 = false;
            const _errs4 = errors;
            if (errors === _errs4) {
              if (Array.isArray(data0)) {
                var valid2 = true;
                const len0 = data0.length;
                for (let i0 = 0; i0 < len0; i0++) {
                  let data1 = data0[i0];
                  const _errs6 = errors;
                  if (typeof data1 !== "string") {
                    const err0 = {
                      instancePath: instancePath + "/allergens/" + i0,
                      schemaPath: "#/components/schemas/Allergen/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    };
                    if (vErrors === null) {
                      vErrors = [err0];
                    } else {
                      vErrors.push(err0);
                    }
                    errors++;
                  }
                  if (!(
                    data1 === "dairy" ||
                    data1 === "egg" ||
                    data1 === "gluten" ||
                    data1 === "peanut" ||
                    data1 === "shellfish" ||
                    data1 === "soy" ||
                    data1 === "tree_nut"
                  )) {
                    const err1 = {
                      instancePath: instancePath + "/allergens/" + i0,
                      schemaPath: "#/components/schemas/Allergen/enum",
                      keyword: "enum",
                      params: { allowedValues: schema43.enum },
                      message: "must be equal to one of the allowed values",
                    };
                    if (vErrors === null) {
                      vErrors = [err1];
                    } else {
                      vErrors.push(err1);
                    }
                    errors++;
                  }
                  var valid2 = _errs6 === errors;
                  if (!valid2) {
                    break;
                  }
                }
              } else {
                const err2 = {
                  instancePath: instancePath + "/allergens",
                  schemaPath: "#/properties/allergens/anyOf/0/type",
                  keyword: "type",
                  params: { type: "array" },
                  message: "must be array",
                };
                if (vErrors === null) {
                  vErrors = [err2];
                } else {
                  vErrors.push(err2);
                }
                errors++;
              }
            }
            var _valid0 = _errs4 === errors;
            valid1 = valid1 || _valid0;
            const _errs9 = errors;
            if (data0 !== null) {
              const err3 = {
                instancePath: instancePath + "/allergens",
                schemaPath: "#/properties/allergens/anyOf/1/type",
                keyword: "type",
                params: { type: "null" },
                message: "must be null",
              };
              if (vErrors === null) {
                vErrors = [err3];
              } else {
                vErrors.push(err3);
              }
              errors++;
            }
            var _valid0 = _errs9 === errors;
            valid1 = valid1 || _valid0;
            if (!valid1) {
              const err4 = {
                instancePath: instancePath + "/allergens",
                schemaPath: "#/properties/allergens/anyOf",
                keyword: "anyOf",
                params: {},
                message: "must match a schema in anyOf",
              };
              if (vErrors === null) {
                vErrors = [err4];
              } else {
                vErrors.push(err4);
              }
              errors++;
              validate31.errors = vErrors;
              return false;
            } else {
              errors = _errs3;
              if (vErrors !== null) {
                if (_errs3) {
                  vErrors.length = _errs3;
                } else {
                  vErrors = null;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.availability !== undefined) {
              let data2 = data.availability;
              const _errs11 = errors;
              if (typeof data2 !== "string") {
                validate31.errors = [
                  {
                    instancePath: instancePath + "/availability",
                    schemaPath: "#/components/schemas/Availability/type",
                    keyword: "type",
                    params: { type: "string" },
                    message: "must be string",
                  },
                ];
                return false;
              }
              if (!(
                data2 === "AVAILABLE" ||
                data2 === "UNAVAILABLE" ||
                data2 === "RESTRICTED"
              )) {
                validate31.errors = [
                  {
                    instancePath: instancePath + "/availability",
                    schemaPath: "#/components/schemas/Availability/enum",
                    keyword: "enum",
                    params: { allowedValues: schema44.enum },
                    message: "must be equal to one of the allowed values",
                  },
                ];
                return false;
              }
              var valid0 = _errs11 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.dish_id !== undefined) {
                const _errs14 = errors;
                if (typeof data.dish_id !== "string") {
                  validate31.errors = [
                    {
                      instancePath: instancePath + "/dish_id",
                      schemaPath: "#/properties/dish_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
                var valid0 = _errs14 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.eta_minutes !== undefined) {
                  let data4 = data.eta_minutes;
                  const _errs16 = errors;
                  const _errs17 = errors;
                  let valid5 = false;
                  const _errs18 = errors;
                  if (!(
                    typeof data4 == "number" &&
                    !(data4 % 1) &&
                    !isNaN(data4)
                  )) {
                    const err5 = {
                      instancePath: instancePath + "/eta_minutes",
                      schemaPath: "#/properties/eta_minutes/anyOf/0/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    };
                    if (vErrors === null) {
                      vErrors = [err5];
                    } else {
                      vErrors.push(err5);
                    }
                    errors++;
                  }
                  var _valid1 = _errs18 === errors;
                  valid5 = valid5 || _valid1;
                  const _errs20 = errors;
                  if (data4 !== null) {
                    const err6 = {
                      instancePath: instancePath + "/eta_minutes",
                      schemaPath: "#/properties/eta_minutes/anyOf/1/type",
                      keyword: "type",
                      params: { type: "null" },
                      message: "must be null",
                    };
                    if (vErrors === null) {
                      vErrors = [err6];
                    } else {
                      vErrors.push(err6);
                    }
                    errors++;
                  }
                  var _valid1 = _errs20 === errors;
                  valid5 = valid5 || _valid1;
                  if (!valid5) {
                    const err7 = {
                      instancePath: instancePath + "/eta_minutes",
                      schemaPath: "#/properties/eta_minutes/anyOf",
                      keyword: "anyOf",
                      params: {},
                      message: "must match a schema in anyOf",
                    };
                    if (vErrors === null) {
                      vErrors = [err7];
                    } else {
                      vErrors.push(err7);
                    }
                    errors++;
                    validate31.errors = vErrors;
                    return false;
                  } else {
                    errors = _errs17;
                    if (vErrors !== null) {
                      if (_errs17) {
                        vErrors.length = _errs17;
                      } else {
                        vErrors = null;
                      }
                    }
                  }
                  var valid0 = _errs16 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.jain_friendly !== undefined) {
                    let data5 = data.jain_friendly;
                    const _errs22 = errors;
                    const _errs23 = errors;
                    let valid6 = false;
                    const _errs24 = errors;
                    if (typeof data5 !== "boolean") {
                      const err8 = {
                        instancePath: instancePath + "/jain_friendly",
                        schemaPath: "#/properties/jain_friendly/anyOf/0/type",
                        keyword: "type",
                        params: { type: "boolean" },
                        message: "must be boolean",
                      };
                      if (vErrors === null) {
                        vErrors = [err8];
                      } else {
                        vErrors.push(err8);
                      }
                      errors++;
                    }
                    var _valid2 = _errs24 === errors;
                    valid6 = valid6 || _valid2;
                    const _errs26 = errors;
                    if (data5 !== null) {
                      const err9 = {
                        instancePath: instancePath + "/jain_friendly",
                        schemaPath: "#/properties/jain_friendly/anyOf/1/type",
                        keyword: "type",
                        params: { type: "null" },
                        message: "must be null",
                      };
                      if (vErrors === null) {
                        vErrors = [err9];
                      } else {
                        vErrors.push(err9);
                      }
                      errors++;
                    }
                    var _valid2 = _errs26 === errors;
                    valid6 = valid6 || _valid2;
                    if (!valid6) {
                      const err10 = {
                        instancePath: instancePath + "/jain_friendly",
                        schemaPath: "#/properties/jain_friendly/anyOf",
                        keyword: "anyOf",
                        params: {},
                        message: "must match a schema in anyOf",
                      };
                      if (vErrors === null) {
                        vErrors = [err10];
                      } else {
                        vErrors.push(err10);
                      }
                      errors++;
                      validate31.errors = vErrors;
                      return false;
                    } else {
                      errors = _errs23;
                      if (vErrors !== null) {
                        if (_errs23) {
                          vErrors.length = _errs23;
                        } else {
                          vErrors = null;
                        }
                      }
                    }
                    var valid0 = _errs22 === errors;
                  } else {
                    var valid0 = true;
                  }
                  if (valid0) {
                    if (data.name !== undefined) {
                      const _errs28 = errors;
                      if (typeof data.name !== "string") {
                        validate31.errors = [
                          {
                            instancePath: instancePath + "/name",
                            schemaPath: "#/properties/name/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                      var valid0 = _errs28 === errors;
                    } else {
                      var valid0 = true;
                    }
                    if (valid0) {
                      if (data.prep_minutes !== undefined) {
                        let data7 = data.prep_minutes;
                        const _errs30 = errors;
                        const _errs31 = errors;
                        let valid7 = false;
                        const _errs32 = errors;
                        if (!(
                          typeof data7 == "number" &&
                          !(data7 % 1) &&
                          !isNaN(data7)
                        )) {
                          const err11 = {
                            instancePath: instancePath + "/prep_minutes",
                            schemaPath:
                              "#/properties/prep_minutes/anyOf/0/type",
                            keyword: "type",
                            params: { type: "integer" },
                            message: "must be integer",
                          };
                          if (vErrors === null) {
                            vErrors = [err11];
                          } else {
                            vErrors.push(err11);
                          }
                          errors++;
                        }
                        var _valid3 = _errs32 === errors;
                        valid7 = valid7 || _valid3;
                        const _errs34 = errors;
                        if (data7 !== null) {
                          const err12 = {
                            instancePath: instancePath + "/prep_minutes",
                            schemaPath:
                              "#/properties/prep_minutes/anyOf/1/type",
                            keyword: "type",
                            params: { type: "null" },
                            message: "must be null",
                          };
                          if (vErrors === null) {
                            vErrors = [err12];
                          } else {
                            vErrors.push(err12);
                          }
                          errors++;
                        }
                        var _valid3 = _errs34 === errors;
                        valid7 = valid7 || _valid3;
                        if (!valid7) {
                          const err13 = {
                            instancePath: instancePath + "/prep_minutes",
                            schemaPath: "#/properties/prep_minutes/anyOf",
                            keyword: "anyOf",
                            params: {},
                            message: "must match a schema in anyOf",
                          };
                          if (vErrors === null) {
                            vErrors = [err13];
                          } else {
                            vErrors.push(err13);
                          }
                          errors++;
                          validate31.errors = vErrors;
                          return false;
                        } else {
                          errors = _errs31;
                          if (vErrors !== null) {
                            if (_errs31) {
                              vErrors.length = _errs31;
                            } else {
                              vErrors = null;
                            }
                          }
                        }
                        var valid0 = _errs30 === errors;
                      } else {
                        var valid0 = true;
                      }
                      if (valid0) {
                        if (data.price_paise !== undefined) {
                          let data8 = data.price_paise;
                          const _errs36 = errors;
                          if (!(
                            typeof data8 == "number" &&
                            !(data8 % 1) &&
                            !isNaN(data8)
                          )) {
                            validate31.errors = [
                              {
                                instancePath: instancePath + "/price_paise",
                                schemaPath: "#/properties/price_paise/type",
                                keyword: "type",
                                params: { type: "integer" },
                                message: "must be integer",
                              },
                            ];
                            return false;
                          }
                          var valid0 = _errs36 === errors;
                        } else {
                          var valid0 = true;
                        }
                        if (valid0) {
                          if (data.spice_level !== undefined) {
                            let data9 = data.spice_level;
                            const _errs38 = errors;
                            const _errs39 = errors;
                            let valid8 = false;
                            const _errs40 = errors;
                            if (!(
                              typeof data9 == "number" &&
                              !(data9 % 1) &&
                              !isNaN(data9)
                            )) {
                              const err14 = {
                                instancePath: instancePath + "/spice_level",
                                schemaPath:
                                  "#/properties/spice_level/anyOf/0/type",
                                keyword: "type",
                                params: { type: "integer" },
                                message: "must be integer",
                              };
                              if (vErrors === null) {
                                vErrors = [err14];
                              } else {
                                vErrors.push(err14);
                              }
                              errors++;
                            }
                            var _valid4 = _errs40 === errors;
                            valid8 = valid8 || _valid4;
                            const _errs42 = errors;
                            if (data9 !== null) {
                              const err15 = {
                                instancePath: instancePath + "/spice_level",
                                schemaPath:
                                  "#/properties/spice_level/anyOf/1/type",
                                keyword: "type",
                                params: { type: "null" },
                                message: "must be null",
                              };
                              if (vErrors === null) {
                                vErrors = [err15];
                              } else {
                                vErrors.push(err15);
                              }
                              errors++;
                            }
                            var _valid4 = _errs42 === errors;
                            valid8 = valid8 || _valid4;
                            if (!valid8) {
                              const err16 = {
                                instancePath: instancePath + "/spice_level",
                                schemaPath: "#/properties/spice_level/anyOf",
                                keyword: "anyOf",
                                params: {},
                                message: "must match a schema in anyOf",
                              };
                              if (vErrors === null) {
                                vErrors = [err16];
                              } else {
                                vErrors.push(err16);
                              }
                              errors++;
                              validate31.errors = vErrors;
                              return false;
                            } else {
                              errors = _errs39;
                              if (vErrors !== null) {
                                if (_errs39) {
                                  vErrors.length = _errs39;
                                } else {
                                  vErrors = null;
                                }
                              }
                            }
                            var valid0 = _errs38 === errors;
                          } else {
                            var valid0 = true;
                          }
                          if (valid0) {
                            if (data.veg_type !== undefined) {
                              let data10 = data.veg_type;
                              const _errs44 = errors;
                              const _errs45 = errors;
                              let valid9 = false;
                              const _errs46 = errors;
                              if (typeof data10 !== "string") {
                                const err17 = {
                                  instancePath: instancePath + "/veg_type",
                                  schemaPath:
                                    "#/components/schemas/VegType/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                };
                                if (vErrors === null) {
                                  vErrors = [err17];
                                } else {
                                  vErrors.push(err17);
                                }
                                errors++;
                              }
                              if (!(
                                data10 === "veg" ||
                                data10 === "egg" ||
                                data10 === "nonveg"
                              )) {
                                const err18 = {
                                  instancePath: instancePath + "/veg_type",
                                  schemaPath:
                                    "#/components/schemas/VegType/enum",
                                  keyword: "enum",
                                  params: { allowedValues: schema45.enum },
                                  message:
                                    "must be equal to one of the allowed values",
                                };
                                if (vErrors === null) {
                                  vErrors = [err18];
                                } else {
                                  vErrors.push(err18);
                                }
                                errors++;
                              }
                              var _valid5 = _errs46 === errors;
                              valid9 = valid9 || _valid5;
                              const _errs49 = errors;
                              if (data10 !== null) {
                                const err19 = {
                                  instancePath: instancePath + "/veg_type",
                                  schemaPath:
                                    "#/properties/veg_type/anyOf/1/type",
                                  keyword: "type",
                                  params: { type: "null" },
                                  message: "must be null",
                                };
                                if (vErrors === null) {
                                  vErrors = [err19];
                                } else {
                                  vErrors.push(err19);
                                }
                                errors++;
                              }
                              var _valid5 = _errs49 === errors;
                              valid9 = valid9 || _valid5;
                              if (!valid9) {
                                const err20 = {
                                  instancePath: instancePath + "/veg_type",
                                  schemaPath: "#/properties/veg_type/anyOf",
                                  keyword: "anyOf",
                                  params: {},
                                  message: "must match a schema in anyOf",
                                };
                                if (vErrors === null) {
                                  vErrors = [err20];
                                } else {
                                  vErrors.push(err20);
                                }
                                errors++;
                                validate31.errors = vErrors;
                                return false;
                              } else {
                                errors = _errs45;
                                if (vErrors !== null) {
                                  if (_errs45) {
                                    vErrors.length = _errs45;
                                  } else {
                                    vErrors = null;
                                  }
                                }
                              }
                              var valid0 = _errs44 === errors;
                            } else {
                              var valid0 = true;
                            }
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate31.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate31.errors = vErrors;
  return errors === 0;
}
validate31.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema46 = {
  additionalProperties: false,
  properties: {
    city: { $ref: "#/components/schemas/City" },
    cuisine: { title: "Cuisine", type: "string" },
    is_open: { title: "Is Open", type: "boolean" },
    name: { title: "Name", type: "string" },
    rating: { title: "Rating", type: "number" },
    restaurant_id: { title: "Restaurant Id", type: "string" },
  },
  required: ["restaurant_id", "name", "city", "cuisine", "rating", "is_open"],
  title: "Restaurant",
  type: "object",
};
const schema47 = {
  enum: ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"],
  title: "City",
  type: "string",
};
function validate33(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate33.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.restaurant_id === undefined && (missing0 = "restaurant_id")) ||
        (data.name === undefined && (missing0 = "name")) ||
        (data.city === undefined && (missing0 = "city")) ||
        (data.cuisine === undefined && (missing0 = "cuisine")) ||
        (data.rating === undefined && (missing0 = "rating")) ||
        (data.is_open === undefined && (missing0 = "is_open"))
      ) {
        validate33.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "city" ||
            key0 === "cuisine" ||
            key0 === "is_open" ||
            key0 === "name" ||
            key0 === "rating" ||
            key0 === "restaurant_id"
          )) {
            validate33.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.city !== undefined) {
            let data0 = data.city;
            const _errs2 = errors;
            if (typeof data0 !== "string") {
              validate33.errors = [
                {
                  instancePath: instancePath + "/city",
                  schemaPath: "#/components/schemas/City/type",
                  keyword: "type",
                  params: { type: "string" },
                  message: "must be string",
                },
              ];
              return false;
            }
            if (!(
              data0 === "Bengaluru" ||
              data0 === "Mumbai" ||
              data0 === "Delhi" ||
              data0 === "Hyderabad" ||
              data0 === "Chennai" ||
              data0 === "Pune"
            )) {
              validate33.errors = [
                {
                  instancePath: instancePath + "/city",
                  schemaPath: "#/components/schemas/City/enum",
                  keyword: "enum",
                  params: { allowedValues: schema47.enum },
                  message: "must be equal to one of the allowed values",
                },
              ];
              return false;
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.cuisine !== undefined) {
              const _errs5 = errors;
              if (typeof data.cuisine !== "string") {
                validate33.errors = [
                  {
                    instancePath: instancePath + "/cuisine",
                    schemaPath: "#/properties/cuisine/type",
                    keyword: "type",
                    params: { type: "string" },
                    message: "must be string",
                  },
                ];
                return false;
              }
              var valid0 = _errs5 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.is_open !== undefined) {
                const _errs7 = errors;
                if (typeof data.is_open !== "boolean") {
                  validate33.errors = [
                    {
                      instancePath: instancePath + "/is_open",
                      schemaPath: "#/properties/is_open/type",
                      keyword: "type",
                      params: { type: "boolean" },
                      message: "must be boolean",
                    },
                  ];
                  return false;
                }
                var valid0 = _errs7 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.name !== undefined) {
                  const _errs9 = errors;
                  if (typeof data.name !== "string") {
                    validate33.errors = [
                      {
                        instancePath: instancePath + "/name",
                        schemaPath: "#/properties/name/type",
                        keyword: "type",
                        params: { type: "string" },
                        message: "must be string",
                      },
                    ];
                    return false;
                  }
                  var valid0 = _errs9 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.rating !== undefined) {
                    const _errs11 = errors;
                    if (!(typeof data.rating == "number")) {
                      validate33.errors = [
                        {
                          instancePath: instancePath + "/rating",
                          schemaPath: "#/properties/rating/type",
                          keyword: "type",
                          params: { type: "number" },
                          message: "must be number",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs11 === errors;
                  } else {
                    var valid0 = true;
                  }
                  if (valid0) {
                    if (data.restaurant_id !== undefined) {
                      const _errs13 = errors;
                      if (typeof data.restaurant_id !== "string") {
                        validate33.errors = [
                          {
                            instancePath: instancePath + "/restaurant_id",
                            schemaPath: "#/properties/restaurant_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                      var valid0 = _errs13 === errors;
                    } else {
                      var valid0 = true;
                    }
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate33.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate33.errors = vErrors;
  return errors === 0;
}
validate33.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate30(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate30.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.restaurant === undefined && (missing0 = "restaurant")) ||
        (data.dish === undefined && (missing0 = "dish")) ||
        (data.rank === undefined && (missing0 = "rank")) ||
        (data.reason === undefined && (missing0 = "reason"))
      ) {
        validate30.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "dish" ||
            key0 === "rank" ||
            key0 === "reason" ||
            key0 === "restaurant"
          )) {
            validate30.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.dish !== undefined) {
            const _errs2 = errors;
            if (
              !validate31(data.dish, {
                instancePath: instancePath + "/dish",
                parentData: data,
                parentDataProperty: "dish",
                rootData,
                dynamicAnchors,
              })
            ) {
              vErrors =
                vErrors === null
                  ? validate31.errors
                  : vErrors.concat(validate31.errors);
              errors = vErrors.length;
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.rank !== undefined) {
              let data1 = data.rank;
              const _errs3 = errors;
              if (!(
                typeof data1 == "number" &&
                !(data1 % 1) &&
                !isNaN(data1)
              )) {
                validate30.errors = [
                  {
                    instancePath: instancePath + "/rank",
                    schemaPath: "#/properties/rank/type",
                    keyword: "type",
                    params: { type: "integer" },
                    message: "must be integer",
                  },
                ];
                return false;
              }
              var valid0 = _errs3 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.reason !== undefined) {
                const _errs5 = errors;
                if (typeof data.reason !== "string") {
                  validate30.errors = [
                    {
                      instancePath: instancePath + "/reason",
                      schemaPath: "#/properties/reason/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
                var valid0 = _errs5 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.restaurant !== undefined) {
                  const _errs7 = errors;
                  if (
                    !validate33(data.restaurant, {
                      instancePath: instancePath + "/restaurant",
                      parentData: data,
                      parentDataProperty: "restaurant",
                      rootData,
                      dynamicAnchors,
                    })
                  ) {
                    vErrors =
                      vErrors === null
                        ? validate33.errors
                        : vErrors.concat(validate33.errors);
                    errors = vErrors.length;
                  }
                  var valid0 = _errs7 === errors;
                } else {
                  var valid0 = true;
                }
              }
            }
          }
        }
      }
    } else {
      validate30.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate30.errors = vErrors;
  return errors === 0;
}
validate30.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate29(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate29.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.recommendation_id === undefined &&
          (missing0 = "recommendation_id")) ||
        (data.cards === undefined && (missing0 = "cards"))
      ) {
        validate29.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(key0 === "cards" || key0 === "recommendation_id")) {
            validate29.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.cards !== undefined) {
            let data0 = data.cards;
            const _errs2 = errors;
            if (errors === _errs2) {
              if (Array.isArray(data0)) {
                var valid1 = true;
                const len0 = data0.length;
                for (let i0 = 0; i0 < len0; i0++) {
                  const _errs4 = errors;
                  if (
                    !validate30(data0[i0], {
                      instancePath: instancePath + "/cards/" + i0,
                      parentData: data0,
                      parentDataProperty: i0,
                      rootData,
                      dynamicAnchors,
                    })
                  ) {
                    vErrors =
                      vErrors === null
                        ? validate30.errors
                        : vErrors.concat(validate30.errors);
                    errors = vErrors.length;
                  }
                  var valid1 = _errs4 === errors;
                  if (!valid1) {
                    break;
                  }
                }
              } else {
                validate29.errors = [
                  {
                    instancePath: instancePath + "/cards",
                    schemaPath: "#/properties/cards/type",
                    keyword: "type",
                    params: { type: "array" },
                    message: "must be array",
                  },
                ];
                return false;
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.recommendation_id !== undefined) {
              const _errs5 = errors;
              if (typeof data.recommendation_id !== "string") {
                validate29.errors = [
                  {
                    instancePath: instancePath + "/recommendation_id",
                    schemaPath: "#/properties/recommendation_id/type",
                    keyword: "type",
                    params: { type: "string" },
                    message: "must be string",
                  },
                ];
                return false;
              }
              var valid0 = _errs5 === errors;
            } else {
              var valid0 = true;
            }
          }
        }
      }
    } else {
      validate29.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate29.errors = vErrors;
  return errors === 0;
}
validate29.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate28(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate28.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate28.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate28.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate28.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              const _errs4 = errors;
              if (
                !validate29(data.payload, {
                  instancePath: instancePath + "/payload",
                  parentData: data,
                  parentDataProperty: "payload",
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate29.errors
                    : vErrors.concat(validate29.errors);
                errors = vErrors.length;
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data2 = data.seq;
                const _errs5 = errors;
                if (!(
                  typeof data2 == "number" &&
                  !(data2 % 1) &&
                  !isNaN(data2)
                )) {
                  validate28.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs5) {
                  if (typeof data2 == "number") {
                    if (data2 < 1 || isNaN(data2)) {
                      validate28.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs5 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs7 = errors;
                  if (errors === _errs7) {
                    if (errors === _errs7) {
                      if (!(typeof data.turn_id === "string")) {
                        validate28.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs7 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data4 = data.type;
                    const _errs9 = errors;
                    if (typeof data4 !== "string") {
                      validate28.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("recommendations" !== data4) {
                      validate28.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "recommendations" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs9 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate28.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate28.errors = vErrors;
  return errors === 0;
}
validate28.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema48 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/CartUpdated" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "cart_updated", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "CartUpdatedEvent",
  type: "object",
};
const schema49 = {
  additionalProperties: false,
  properties: { cart: { $ref: "#/components/schemas/Cart" } },
  required: ["cart"],
  title: "CartUpdated",
  type: "object",
};
const schema50 = {
  additionalProperties: false,
  properties: {
    blockers: {
      items: { $ref: "#/components/schemas/ErrorCode" },
      title: "Blockers",
      type: "array",
    },
    cart_id: { title: "Cart Id", type: "string" },
    cart_version: { title: "Cart Version", type: "integer" },
    constraints: { $ref: "#/components/schemas/Constraints" },
    eta_minutes: {
      anyOf: [{ type: "integer" }, { type: "null" }],
      title: "Eta Minutes",
    },
    fees_paise: { title: "Fees Paise", type: "integer" },
    items: {
      items: { $ref: "#/components/schemas/CartLine" },
      title: "Items",
      type: "array",
    },
    max_total_paise: { title: "Max Total Paise", type: "integer" },
    restaurant_id: {
      anyOf: [{ type: "string" }, { type: "null" }],
      title: "Restaurant Id",
    },
    subtotal_paise: { title: "Subtotal Paise", type: "integer" },
    total_paise: { title: "Total Paise", type: "integer" },
  },
  required: [
    "cart_id",
    "cart_version",
    "restaurant_id",
    "items",
    "subtotal_paise",
    "fees_paise",
    "total_paise",
    "eta_minutes",
    "constraints",
    "max_total_paise",
    "blockers",
  ],
  title: "Cart",
  type: "object",
};
const schema51 = {
  enum: [
    "INVALID_ARGUMENT",
    "NOT_FOUND",
    "UNKNOWN_ALLERGEN",
    "UNAUTHENTICATED",
    "CSRF_FAILED",
    "RATE_LIMITED",
    "TEMPORARILY_UNAVAILABLE",
    "ALLERGEN_BLOCKED",
    "DIET_BLOCKED",
    "CONSTRAINT_WEAKENING",
    "BUDGET_EXCEEDED",
    "ETA_EXCEEDED",
    "RESTAURANT_CLOSED",
    "DISH_UNAVAILABLE",
    "CART_CONFLICT",
    "CART_RESTAURANT_CONFLICT",
    "EMPTY_CART",
    "STALE_PREVIEW",
    "EXPIRED_CONFIRMATION",
    "CONFIRMATION_CONSUMED",
    "INVALID_HIGH_VALUE_CHALLENGE",
    "CANCELLATION_NOT_ALLOWED",
    "IDEMPOTENCY_CONFLICT",
    "IDEMPOTENCY_EXPIRED",
    "SHARED_ITEM_BLOCKED",
  ],
  title: "ErrorCode",
  type: "string",
};
const schema54 = {
  additionalProperties: false,
  properties: {
    diner_membership_id: {
      anyOf: [{ type: "string" }, { type: "null" }],
      title: "Diner Membership Id",
    },
    dish_id: { title: "Dish Id", type: "string" },
    line_total_paise: { title: "Line Total Paise", type: "integer" },
    name: { title: "Name", type: "string" },
    quantity: { title: "Quantity", type: "integer" },
    unit_price_paise: { title: "Unit Price Paise", type: "integer" },
  },
  required: [
    "dish_id",
    "name",
    "quantity",
    "unit_price_paise",
    "line_total_paise",
  ],
  title: "CartLine",
  type: "object",
};
const schema52 = {
  additionalProperties: false,
  properties: {
    diet: { anyOf: [{ $ref: "#/components/schemas/Diet" }, { type: "null" }] },
    excluded_allergens: {
      anyOf: [
        {
          items: { maxLength: 64, type: "string" },
          maxItems: 32,
          type: "array",
        },
        { type: "null" },
      ],
      title: "Excluded Allergens",
    },
    max_eta_minutes: {
      anyOf: [
        { maximum: 2147483647, minimum: 0, type: "integer" },
        { type: "null" },
      ],
      title: "Max Eta Minutes",
    },
    max_total_paise: {
      anyOf: [
        { maximum: 1000000000000, minimum: 0, type: "integer" },
        { type: "null" },
      ],
      title: "Max Total Paise",
    },
  },
  title: "Constraints",
  type: "object",
};
const schema53 = {
  enum: ["veg", "jain", "eggetarian", "nonveg"],
  title: "Diet",
  type: "string",
};
const func3 = ucs2length;
function validate41(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate41.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      const _errs1 = errors;
      for (const key0 in data) {
        if (!(
          key0 === "diet" ||
          key0 === "excluded_allergens" ||
          key0 === "max_eta_minutes" ||
          key0 === "max_total_paise"
        )) {
          validate41.errors = [
            {
              instancePath,
              schemaPath: "#/additionalProperties",
              keyword: "additionalProperties",
              params: { additionalProperty: key0 },
              message: "must NOT have additional properties",
            },
          ];
          return false;
          break;
        }
      }
      if (_errs1 === errors) {
        if (data.diet !== undefined) {
          let data0 = data.diet;
          const _errs2 = errors;
          const _errs3 = errors;
          let valid1 = false;
          const _errs4 = errors;
          if (typeof data0 !== "string") {
            const err0 = {
              instancePath: instancePath + "/diet",
              schemaPath: "#/components/schemas/Diet/type",
              keyword: "type",
              params: { type: "string" },
              message: "must be string",
            };
            if (vErrors === null) {
              vErrors = [err0];
            } else {
              vErrors.push(err0);
            }
            errors++;
          }
          if (!(
            data0 === "veg" ||
            data0 === "jain" ||
            data0 === "eggetarian" ||
            data0 === "nonveg"
          )) {
            const err1 = {
              instancePath: instancePath + "/diet",
              schemaPath: "#/components/schemas/Diet/enum",
              keyword: "enum",
              params: { allowedValues: schema53.enum },
              message: "must be equal to one of the allowed values",
            };
            if (vErrors === null) {
              vErrors = [err1];
            } else {
              vErrors.push(err1);
            }
            errors++;
          }
          var _valid0 = _errs4 === errors;
          valid1 = valid1 || _valid0;
          const _errs7 = errors;
          if (data0 !== null) {
            const err2 = {
              instancePath: instancePath + "/diet",
              schemaPath: "#/properties/diet/anyOf/1/type",
              keyword: "type",
              params: { type: "null" },
              message: "must be null",
            };
            if (vErrors === null) {
              vErrors = [err2];
            } else {
              vErrors.push(err2);
            }
            errors++;
          }
          var _valid0 = _errs7 === errors;
          valid1 = valid1 || _valid0;
          if (!valid1) {
            const err3 = {
              instancePath: instancePath + "/diet",
              schemaPath: "#/properties/diet/anyOf",
              keyword: "anyOf",
              params: {},
              message: "must match a schema in anyOf",
            };
            if (vErrors === null) {
              vErrors = [err3];
            } else {
              vErrors.push(err3);
            }
            errors++;
            validate41.errors = vErrors;
            return false;
          } else {
            errors = _errs3;
            if (vErrors !== null) {
              if (_errs3) {
                vErrors.length = _errs3;
              } else {
                vErrors = null;
              }
            }
          }
          var valid0 = _errs2 === errors;
        } else {
          var valid0 = true;
        }
        if (valid0) {
          if (data.excluded_allergens !== undefined) {
            let data1 = data.excluded_allergens;
            const _errs9 = errors;
            const _errs10 = errors;
            let valid3 = false;
            const _errs11 = errors;
            if (errors === _errs11) {
              if (Array.isArray(data1)) {
                if (data1.length > 32) {
                  const err4 = {
                    instancePath: instancePath + "/excluded_allergens",
                    schemaPath:
                      "#/properties/excluded_allergens/anyOf/0/maxItems",
                    keyword: "maxItems",
                    params: { limit: 32 },
                    message: "must NOT have more than 32 items",
                  };
                  if (vErrors === null) {
                    vErrors = [err4];
                  } else {
                    vErrors.push(err4);
                  }
                  errors++;
                } else {
                  var valid4 = true;
                  const len0 = data1.length;
                  for (let i0 = 0; i0 < len0; i0++) {
                    let data2 = data1[i0];
                    const _errs13 = errors;
                    if (errors === _errs13) {
                      if (typeof data2 === "string") {
                        if (func3(data2) > 64) {
                          const err5 = {
                            instancePath:
                              instancePath + "/excluded_allergens/" + i0,
                            schemaPath:
                              "#/properties/excluded_allergens/anyOf/0/items/maxLength",
                            keyword: "maxLength",
                            params: { limit: 64 },
                            message: "must NOT have more than 64 characters",
                          };
                          if (vErrors === null) {
                            vErrors = [err5];
                          } else {
                            vErrors.push(err5);
                          }
                          errors++;
                        }
                      } else {
                        const err6 = {
                          instancePath:
                            instancePath + "/excluded_allergens/" + i0,
                          schemaPath:
                            "#/properties/excluded_allergens/anyOf/0/items/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        };
                        if (vErrors === null) {
                          vErrors = [err6];
                        } else {
                          vErrors.push(err6);
                        }
                        errors++;
                      }
                    }
                    var valid4 = _errs13 === errors;
                    if (!valid4) {
                      break;
                    }
                  }
                }
              } else {
                const err7 = {
                  instancePath: instancePath + "/excluded_allergens",
                  schemaPath: "#/properties/excluded_allergens/anyOf/0/type",
                  keyword: "type",
                  params: { type: "array" },
                  message: "must be array",
                };
                if (vErrors === null) {
                  vErrors = [err7];
                } else {
                  vErrors.push(err7);
                }
                errors++;
              }
            }
            var _valid1 = _errs11 === errors;
            valid3 = valid3 || _valid1;
            const _errs15 = errors;
            if (data1 !== null) {
              const err8 = {
                instancePath: instancePath + "/excluded_allergens",
                schemaPath: "#/properties/excluded_allergens/anyOf/1/type",
                keyword: "type",
                params: { type: "null" },
                message: "must be null",
              };
              if (vErrors === null) {
                vErrors = [err8];
              } else {
                vErrors.push(err8);
              }
              errors++;
            }
            var _valid1 = _errs15 === errors;
            valid3 = valid3 || _valid1;
            if (!valid3) {
              const err9 = {
                instancePath: instancePath + "/excluded_allergens",
                schemaPath: "#/properties/excluded_allergens/anyOf",
                keyword: "anyOf",
                params: {},
                message: "must match a schema in anyOf",
              };
              if (vErrors === null) {
                vErrors = [err9];
              } else {
                vErrors.push(err9);
              }
              errors++;
              validate41.errors = vErrors;
              return false;
            } else {
              errors = _errs10;
              if (vErrors !== null) {
                if (_errs10) {
                  vErrors.length = _errs10;
                } else {
                  vErrors = null;
                }
              }
            }
            var valid0 = _errs9 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.max_eta_minutes !== undefined) {
              let data3 = data.max_eta_minutes;
              const _errs17 = errors;
              const _errs18 = errors;
              let valid5 = false;
              const _errs19 = errors;
              if (!(
                typeof data3 == "number" &&
                !(data3 % 1) &&
                !isNaN(data3)
              )) {
                const err10 = {
                  instancePath: instancePath + "/max_eta_minutes",
                  schemaPath: "#/properties/max_eta_minutes/anyOf/0/type",
                  keyword: "type",
                  params: { type: "integer" },
                  message: "must be integer",
                };
                if (vErrors === null) {
                  vErrors = [err10];
                } else {
                  vErrors.push(err10);
                }
                errors++;
              }
              if (errors === _errs19) {
                if (typeof data3 == "number") {
                  if (data3 > 2147483647 || isNaN(data3)) {
                    const err11 = {
                      instancePath: instancePath + "/max_eta_minutes",
                      schemaPath:
                        "#/properties/max_eta_minutes/anyOf/0/maximum",
                      keyword: "maximum",
                      params: { comparison: "<=", limit: 2147483647 },
                      message: "must be <= 2147483647",
                    };
                    if (vErrors === null) {
                      vErrors = [err11];
                    } else {
                      vErrors.push(err11);
                    }
                    errors++;
                  } else {
                    if (data3 < 0 || isNaN(data3)) {
                      const err12 = {
                        instancePath: instancePath + "/max_eta_minutes",
                        schemaPath:
                          "#/properties/max_eta_minutes/anyOf/0/minimum",
                        keyword: "minimum",
                        params: { comparison: ">=", limit: 0 },
                        message: "must be >= 0",
                      };
                      if (vErrors === null) {
                        vErrors = [err12];
                      } else {
                        vErrors.push(err12);
                      }
                      errors++;
                    }
                  }
                }
              }
              var _valid2 = _errs19 === errors;
              valid5 = valid5 || _valid2;
              const _errs21 = errors;
              if (data3 !== null) {
                const err13 = {
                  instancePath: instancePath + "/max_eta_minutes",
                  schemaPath: "#/properties/max_eta_minutes/anyOf/1/type",
                  keyword: "type",
                  params: { type: "null" },
                  message: "must be null",
                };
                if (vErrors === null) {
                  vErrors = [err13];
                } else {
                  vErrors.push(err13);
                }
                errors++;
              }
              var _valid2 = _errs21 === errors;
              valid5 = valid5 || _valid2;
              if (!valid5) {
                const err14 = {
                  instancePath: instancePath + "/max_eta_minutes",
                  schemaPath: "#/properties/max_eta_minutes/anyOf",
                  keyword: "anyOf",
                  params: {},
                  message: "must match a schema in anyOf",
                };
                if (vErrors === null) {
                  vErrors = [err14];
                } else {
                  vErrors.push(err14);
                }
                errors++;
                validate41.errors = vErrors;
                return false;
              } else {
                errors = _errs18;
                if (vErrors !== null) {
                  if (_errs18) {
                    vErrors.length = _errs18;
                  } else {
                    vErrors = null;
                  }
                }
              }
              var valid0 = _errs17 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.max_total_paise !== undefined) {
                let data4 = data.max_total_paise;
                const _errs23 = errors;
                const _errs24 = errors;
                let valid6 = false;
                const _errs25 = errors;
                if (!(
                  typeof data4 == "number" &&
                  !(data4 % 1) &&
                  !isNaN(data4)
                )) {
                  const err15 = {
                    instancePath: instancePath + "/max_total_paise",
                    schemaPath: "#/properties/max_total_paise/anyOf/0/type",
                    keyword: "type",
                    params: { type: "integer" },
                    message: "must be integer",
                  };
                  if (vErrors === null) {
                    vErrors = [err15];
                  } else {
                    vErrors.push(err15);
                  }
                  errors++;
                }
                if (errors === _errs25) {
                  if (typeof data4 == "number") {
                    if (data4 > 1000000000000 || isNaN(data4)) {
                      const err16 = {
                        instancePath: instancePath + "/max_total_paise",
                        schemaPath:
                          "#/properties/max_total_paise/anyOf/0/maximum",
                        keyword: "maximum",
                        params: { comparison: "<=", limit: 1000000000000 },
                        message: "must be <= 1000000000000",
                      };
                      if (vErrors === null) {
                        vErrors = [err16];
                      } else {
                        vErrors.push(err16);
                      }
                      errors++;
                    } else {
                      if (data4 < 0 || isNaN(data4)) {
                        const err17 = {
                          instancePath: instancePath + "/max_total_paise",
                          schemaPath:
                            "#/properties/max_total_paise/anyOf/0/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 0 },
                          message: "must be >= 0",
                        };
                        if (vErrors === null) {
                          vErrors = [err17];
                        } else {
                          vErrors.push(err17);
                        }
                        errors++;
                      }
                    }
                  }
                }
                var _valid3 = _errs25 === errors;
                valid6 = valid6 || _valid3;
                const _errs27 = errors;
                if (data4 !== null) {
                  const err18 = {
                    instancePath: instancePath + "/max_total_paise",
                    schemaPath: "#/properties/max_total_paise/anyOf/1/type",
                    keyword: "type",
                    params: { type: "null" },
                    message: "must be null",
                  };
                  if (vErrors === null) {
                    vErrors = [err18];
                  } else {
                    vErrors.push(err18);
                  }
                  errors++;
                }
                var _valid3 = _errs27 === errors;
                valid6 = valid6 || _valid3;
                if (!valid6) {
                  const err19 = {
                    instancePath: instancePath + "/max_total_paise",
                    schemaPath: "#/properties/max_total_paise/anyOf",
                    keyword: "anyOf",
                    params: {},
                    message: "must match a schema in anyOf",
                  };
                  if (vErrors === null) {
                    vErrors = [err19];
                  } else {
                    vErrors.push(err19);
                  }
                  errors++;
                  validate41.errors = vErrors;
                  return false;
                } else {
                  errors = _errs24;
                  if (vErrors !== null) {
                    if (_errs24) {
                      vErrors.length = _errs24;
                    } else {
                      vErrors = null;
                    }
                  }
                }
                var valid0 = _errs23 === errors;
              } else {
                var valid0 = true;
              }
            }
          }
        }
      }
    } else {
      validate41.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate41.errors = vErrors;
  return errors === 0;
}
validate41.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate40(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate40.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.cart_id === undefined && (missing0 = "cart_id")) ||
        (data.cart_version === undefined && (missing0 = "cart_version")) ||
        (data.restaurant_id === undefined && (missing0 = "restaurant_id")) ||
        (data.items === undefined && (missing0 = "items")) ||
        (data.subtotal_paise === undefined && (missing0 = "subtotal_paise")) ||
        (data.fees_paise === undefined && (missing0 = "fees_paise")) ||
        (data.total_paise === undefined && (missing0 = "total_paise")) ||
        (data.eta_minutes === undefined && (missing0 = "eta_minutes")) ||
        (data.constraints === undefined && (missing0 = "constraints")) ||
        (data.max_total_paise === undefined &&
          (missing0 = "max_total_paise")) ||
        (data.blockers === undefined && (missing0 = "blockers"))
      ) {
        validate40.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!func1.call(schema50.properties, key0)) {
            validate40.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.blockers !== undefined) {
            let data0 = data.blockers;
            const _errs2 = errors;
            if (errors === _errs2) {
              if (Array.isArray(data0)) {
                var valid1 = true;
                const len0 = data0.length;
                for (let i0 = 0; i0 < len0; i0++) {
                  let data1 = data0[i0];
                  const _errs4 = errors;
                  if (typeof data1 !== "string") {
                    validate40.errors = [
                      {
                        instancePath: instancePath + "/blockers/" + i0,
                        schemaPath: "#/components/schemas/ErrorCode/type",
                        keyword: "type",
                        params: { type: "string" },
                        message: "must be string",
                      },
                    ];
                    return false;
                  }
                  if (!(
                    data1 === "INVALID_ARGUMENT" ||
                    data1 === "NOT_FOUND" ||
                    data1 === "UNKNOWN_ALLERGEN" ||
                    data1 === "UNAUTHENTICATED" ||
                    data1 === "CSRF_FAILED" ||
                    data1 === "RATE_LIMITED" ||
                    data1 === "TEMPORARILY_UNAVAILABLE" ||
                    data1 === "ALLERGEN_BLOCKED" ||
                    data1 === "DIET_BLOCKED" ||
                    data1 === "CONSTRAINT_WEAKENING" ||
                    data1 === "BUDGET_EXCEEDED" ||
                    data1 === "ETA_EXCEEDED" ||
                    data1 === "RESTAURANT_CLOSED" ||
                    data1 === "DISH_UNAVAILABLE" ||
                    data1 === "CART_CONFLICT" ||
                    data1 === "CART_RESTAURANT_CONFLICT" ||
                    data1 === "EMPTY_CART" ||
                    data1 === "STALE_PREVIEW" ||
                    data1 === "EXPIRED_CONFIRMATION" ||
                    data1 === "CONFIRMATION_CONSUMED" ||
                    data1 === "INVALID_HIGH_VALUE_CHALLENGE" ||
                    data1 === "CANCELLATION_NOT_ALLOWED" ||
                    data1 === "IDEMPOTENCY_CONFLICT" ||
                    data1 === "IDEMPOTENCY_EXPIRED" ||
                    data1 === "SHARED_ITEM_BLOCKED"
                  )) {
                    validate40.errors = [
                      {
                        instancePath: instancePath + "/blockers/" + i0,
                        schemaPath: "#/components/schemas/ErrorCode/enum",
                        keyword: "enum",
                        params: { allowedValues: schema51.enum },
                        message: "must be equal to one of the allowed values",
                      },
                    ];
                    return false;
                  }
                  var valid1 = _errs4 === errors;
                  if (!valid1) {
                    break;
                  }
                }
              } else {
                validate40.errors = [
                  {
                    instancePath: instancePath + "/blockers",
                    schemaPath: "#/properties/blockers/type",
                    keyword: "type",
                    params: { type: "array" },
                    message: "must be array",
                  },
                ];
                return false;
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.cart_id !== undefined) {
              const _errs7 = errors;
              if (typeof data.cart_id !== "string") {
                validate40.errors = [
                  {
                    instancePath: instancePath + "/cart_id",
                    schemaPath: "#/properties/cart_id/type",
                    keyword: "type",
                    params: { type: "string" },
                    message: "must be string",
                  },
                ];
                return false;
              }
              var valid0 = _errs7 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.cart_version !== undefined) {
                let data3 = data.cart_version;
                const _errs9 = errors;
                if (!(
                  typeof data3 == "number" &&
                  !(data3 % 1) &&
                  !isNaN(data3)
                )) {
                  validate40.errors = [
                    {
                      instancePath: instancePath + "/cart_version",
                      schemaPath: "#/properties/cart_version/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                var valid0 = _errs9 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.constraints !== undefined) {
                  const _errs11 = errors;
                  if (
                    !validate41(data.constraints, {
                      instancePath: instancePath + "/constraints",
                      parentData: data,
                      parentDataProperty: "constraints",
                      rootData,
                      dynamicAnchors,
                    })
                  ) {
                    vErrors =
                      vErrors === null
                        ? validate41.errors
                        : vErrors.concat(validate41.errors);
                    errors = vErrors.length;
                  }
                  var valid0 = _errs11 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.eta_minutes !== undefined) {
                    let data5 = data.eta_minutes;
                    const _errs12 = errors;
                    const _errs13 = errors;
                    let valid3 = false;
                    const _errs14 = errors;
                    if (!(
                      typeof data5 == "number" &&
                      !(data5 % 1) &&
                      !isNaN(data5)
                    )) {
                      const err0 = {
                        instancePath: instancePath + "/eta_minutes",
                        schemaPath: "#/properties/eta_minutes/anyOf/0/type",
                        keyword: "type",
                        params: { type: "integer" },
                        message: "must be integer",
                      };
                      if (vErrors === null) {
                        vErrors = [err0];
                      } else {
                        vErrors.push(err0);
                      }
                      errors++;
                    }
                    var _valid0 = _errs14 === errors;
                    valid3 = valid3 || _valid0;
                    const _errs16 = errors;
                    if (data5 !== null) {
                      const err1 = {
                        instancePath: instancePath + "/eta_minutes",
                        schemaPath: "#/properties/eta_minutes/anyOf/1/type",
                        keyword: "type",
                        params: { type: "null" },
                        message: "must be null",
                      };
                      if (vErrors === null) {
                        vErrors = [err1];
                      } else {
                        vErrors.push(err1);
                      }
                      errors++;
                    }
                    var _valid0 = _errs16 === errors;
                    valid3 = valid3 || _valid0;
                    if (!valid3) {
                      const err2 = {
                        instancePath: instancePath + "/eta_minutes",
                        schemaPath: "#/properties/eta_minutes/anyOf",
                        keyword: "anyOf",
                        params: {},
                        message: "must match a schema in anyOf",
                      };
                      if (vErrors === null) {
                        vErrors = [err2];
                      } else {
                        vErrors.push(err2);
                      }
                      errors++;
                      validate40.errors = vErrors;
                      return false;
                    } else {
                      errors = _errs13;
                      if (vErrors !== null) {
                        if (_errs13) {
                          vErrors.length = _errs13;
                        } else {
                          vErrors = null;
                        }
                      }
                    }
                    var valid0 = _errs12 === errors;
                  } else {
                    var valid0 = true;
                  }
                  if (valid0) {
                    if (data.fees_paise !== undefined) {
                      let data6 = data.fees_paise;
                      const _errs18 = errors;
                      if (!(
                        typeof data6 == "number" &&
                        !(data6 % 1) &&
                        !isNaN(data6)
                      )) {
                        validate40.errors = [
                          {
                            instancePath: instancePath + "/fees_paise",
                            schemaPath: "#/properties/fees_paise/type",
                            keyword: "type",
                            params: { type: "integer" },
                            message: "must be integer",
                          },
                        ];
                        return false;
                      }
                      var valid0 = _errs18 === errors;
                    } else {
                      var valid0 = true;
                    }
                    if (valid0) {
                      if (data.items !== undefined) {
                        let data7 = data.items;
                        const _errs20 = errors;
                        if (errors === _errs20) {
                          if (Array.isArray(data7)) {
                            var valid4 = true;
                            const len1 = data7.length;
                            for (let i1 = 0; i1 < len1; i1++) {
                              let data8 = data7[i1];
                              const _errs22 = errors;
                              const _errs23 = errors;
                              if (errors === _errs23) {
                                if (
                                  data8 &&
                                  typeof data8 == "object" &&
                                  !Array.isArray(data8)
                                ) {
                                  let missing1;
                                  if (
                                    (data8.dish_id === undefined &&
                                      (missing1 = "dish_id")) ||
                                    (data8.name === undefined &&
                                      (missing1 = "name")) ||
                                    (data8.quantity === undefined &&
                                      (missing1 = "quantity")) ||
                                    (data8.unit_price_paise === undefined &&
                                      (missing1 = "unit_price_paise")) ||
                                    (data8.line_total_paise === undefined &&
                                      (missing1 = "line_total_paise"))
                                  ) {
                                    validate40.errors = [
                                      {
                                        instancePath:
                                          instancePath + "/items/" + i1,
                                        schemaPath:
                                          "#/components/schemas/CartLine/required",
                                        keyword: "required",
                                        params: { missingProperty: missing1 },
                                        message:
                                          "must have required property '" +
                                          missing1 +
                                          "'",
                                      },
                                    ];
                                    return false;
                                  } else {
                                    const _errs25 = errors;
                                    for (const key1 in data8) {
                                      if (!(
                                        key1 === "diner_membership_id" ||
                                        key1 === "dish_id" ||
                                        key1 === "line_total_paise" ||
                                        key1 === "name" ||
                                        key1 === "quantity" ||
                                        key1 === "unit_price_paise"
                                      )) {
                                        validate40.errors = [
                                          {
                                            instancePath:
                                              instancePath + "/items/" + i1,
                                            schemaPath:
                                              "#/components/schemas/CartLine/additionalProperties",
                                            keyword: "additionalProperties",
                                            params: {
                                              additionalProperty: key1,
                                            },
                                            message:
                                              "must NOT have additional properties",
                                          },
                                        ];
                                        return false;
                                        break;
                                      }
                                    }
                                    if (_errs25 === errors) {
                                      if (
                                        data8.diner_membership_id !== undefined
                                      ) {
                                        let data9 = data8.diner_membership_id;
                                        const _errs26 = errors;
                                        const _errs27 = errors;
                                        let valid7 = false;
                                        const _errs28 = errors;
                                        if (typeof data9 !== "string") {
                                          const err3 = {
                                            instancePath:
                                              instancePath +
                                              "/items/" +
                                              i1 +
                                              "/diner_membership_id",
                                            schemaPath:
                                              "#/components/schemas/CartLine/properties/diner_membership_id/anyOf/0/type",
                                            keyword: "type",
                                            params: { type: "string" },
                                            message: "must be string",
                                          };
                                          if (vErrors === null) {
                                            vErrors = [err3];
                                          } else {
                                            vErrors.push(err3);
                                          }
                                          errors++;
                                        }
                                        var _valid1 = _errs28 === errors;
                                        valid7 = valid7 || _valid1;
                                        const _errs30 = errors;
                                        if (data9 !== null) {
                                          const err4 = {
                                            instancePath:
                                              instancePath +
                                              "/items/" +
                                              i1 +
                                              "/diner_membership_id",
                                            schemaPath:
                                              "#/components/schemas/CartLine/properties/diner_membership_id/anyOf/1/type",
                                            keyword: "type",
                                            params: { type: "null" },
                                            message: "must be null",
                                          };
                                          if (vErrors === null) {
                                            vErrors = [err4];
                                          } else {
                                            vErrors.push(err4);
                                          }
                                          errors++;
                                        }
                                        var _valid1 = _errs30 === errors;
                                        valid7 = valid7 || _valid1;
                                        if (!valid7) {
                                          const err5 = {
                                            instancePath:
                                              instancePath +
                                              "/items/" +
                                              i1 +
                                              "/diner_membership_id",
                                            schemaPath:
                                              "#/components/schemas/CartLine/properties/diner_membership_id/anyOf",
                                            keyword: "anyOf",
                                            params: {},
                                            message:
                                              "must match a schema in anyOf",
                                          };
                                          if (vErrors === null) {
                                            vErrors = [err5];
                                          } else {
                                            vErrors.push(err5);
                                          }
                                          errors++;
                                          validate40.errors = vErrors;
                                          return false;
                                        } else {
                                          errors = _errs27;
                                          if (vErrors !== null) {
                                            if (_errs27) {
                                              vErrors.length = _errs27;
                                            } else {
                                              vErrors = null;
                                            }
                                          }
                                        }
                                        var valid6 = _errs26 === errors;
                                      } else {
                                        var valid6 = true;
                                      }
                                      if (valid6) {
                                        if (data8.dish_id !== undefined) {
                                          const _errs32 = errors;
                                          if (
                                            typeof data8.dish_id !== "string"
                                          ) {
                                            validate40.errors = [
                                              {
                                                instancePath:
                                                  instancePath +
                                                  "/items/" +
                                                  i1 +
                                                  "/dish_id",
                                                schemaPath:
                                                  "#/components/schemas/CartLine/properties/dish_id/type",
                                                keyword: "type",
                                                params: { type: "string" },
                                                message: "must be string",
                                              },
                                            ];
                                            return false;
                                          }
                                          var valid6 = _errs32 === errors;
                                        } else {
                                          var valid6 = true;
                                        }
                                        if (valid6) {
                                          if (
                                            data8.line_total_paise !== undefined
                                          ) {
                                            let data11 = data8.line_total_paise;
                                            const _errs34 = errors;
                                            if (!(
                                              typeof data11 == "number" &&
                                              !(data11 % 1) &&
                                              !isNaN(data11)
                                            )) {
                                              validate40.errors = [
                                                {
                                                  instancePath:
                                                    instancePath +
                                                    "/items/" +
                                                    i1 +
                                                    "/line_total_paise",
                                                  schemaPath:
                                                    "#/components/schemas/CartLine/properties/line_total_paise/type",
                                                  keyword: "type",
                                                  params: { type: "integer" },
                                                  message: "must be integer",
                                                },
                                              ];
                                              return false;
                                            }
                                            var valid6 = _errs34 === errors;
                                          } else {
                                            var valid6 = true;
                                          }
                                          if (valid6) {
                                            if (data8.name !== undefined) {
                                              const _errs36 = errors;
                                              if (
                                                typeof data8.name !== "string"
                                              ) {
                                                validate40.errors = [
                                                  {
                                                    instancePath:
                                                      instancePath +
                                                      "/items/" +
                                                      i1 +
                                                      "/name",
                                                    schemaPath:
                                                      "#/components/schemas/CartLine/properties/name/type",
                                                    keyword: "type",
                                                    params: { type: "string" },
                                                    message: "must be string",
                                                  },
                                                ];
                                                return false;
                                              }
                                              var valid6 = _errs36 === errors;
                                            } else {
                                              var valid6 = true;
                                            }
                                            if (valid6) {
                                              if (
                                                data8.quantity !== undefined
                                              ) {
                                                let data13 = data8.quantity;
                                                const _errs38 = errors;
                                                if (!(
                                                  typeof data13 == "number" &&
                                                  !(data13 % 1) &&
                                                  !isNaN(data13)
                                                )) {
                                                  validate40.errors = [
                                                    {
                                                      instancePath:
                                                        instancePath +
                                                        "/items/" +
                                                        i1 +
                                                        "/quantity",
                                                      schemaPath:
                                                        "#/components/schemas/CartLine/properties/quantity/type",
                                                      keyword: "type",
                                                      params: {
                                                        type: "integer",
                                                      },
                                                      message:
                                                        "must be integer",
                                                    },
                                                  ];
                                                  return false;
                                                }
                                                var valid6 = _errs38 === errors;
                                              } else {
                                                var valid6 = true;
                                              }
                                              if (valid6) {
                                                if (
                                                  data8.unit_price_paise !==
                                                  undefined
                                                ) {
                                                  let data14 =
                                                    data8.unit_price_paise;
                                                  const _errs40 = errors;
                                                  if (!(
                                                    typeof data14 == "number" &&
                                                    !(data14 % 1) &&
                                                    !isNaN(data14)
                                                  )) {
                                                    validate40.errors = [
                                                      {
                                                        instancePath:
                                                          instancePath +
                                                          "/items/" +
                                                          i1 +
                                                          "/unit_price_paise",
                                                        schemaPath:
                                                          "#/components/schemas/CartLine/properties/unit_price_paise/type",
                                                        keyword: "type",
                                                        params: {
                                                          type: "integer",
                                                        },
                                                        message:
                                                          "must be integer",
                                                      },
                                                    ];
                                                    return false;
                                                  }
                                                  var valid6 =
                                                    _errs40 === errors;
                                                } else {
                                                  var valid6 = true;
                                                }
                                              }
                                            }
                                          }
                                        }
                                      }
                                    }
                                  }
                                } else {
                                  validate40.errors = [
                                    {
                                      instancePath:
                                        instancePath + "/items/" + i1,
                                      schemaPath:
                                        "#/components/schemas/CartLine/type",
                                      keyword: "type",
                                      params: { type: "object" },
                                      message: "must be object",
                                    },
                                  ];
                                  return false;
                                }
                              }
                              var valid4 = _errs22 === errors;
                              if (!valid4) {
                                break;
                              }
                            }
                          } else {
                            validate40.errors = [
                              {
                                instancePath: instancePath + "/items",
                                schemaPath: "#/properties/items/type",
                                keyword: "type",
                                params: { type: "array" },
                                message: "must be array",
                              },
                            ];
                            return false;
                          }
                        }
                        var valid0 = _errs20 === errors;
                      } else {
                        var valid0 = true;
                      }
                      if (valid0) {
                        if (data.max_total_paise !== undefined) {
                          let data15 = data.max_total_paise;
                          const _errs42 = errors;
                          if (!(
                            typeof data15 == "number" &&
                            !(data15 % 1) &&
                            !isNaN(data15)
                          )) {
                            validate40.errors = [
                              {
                                instancePath: instancePath + "/max_total_paise",
                                schemaPath: "#/properties/max_total_paise/type",
                                keyword: "type",
                                params: { type: "integer" },
                                message: "must be integer",
                              },
                            ];
                            return false;
                          }
                          var valid0 = _errs42 === errors;
                        } else {
                          var valid0 = true;
                        }
                        if (valid0) {
                          if (data.restaurant_id !== undefined) {
                            let data16 = data.restaurant_id;
                            const _errs44 = errors;
                            const _errs45 = errors;
                            let valid8 = false;
                            const _errs46 = errors;
                            if (typeof data16 !== "string") {
                              const err6 = {
                                instancePath: instancePath + "/restaurant_id",
                                schemaPath:
                                  "#/properties/restaurant_id/anyOf/0/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              };
                              if (vErrors === null) {
                                vErrors = [err6];
                              } else {
                                vErrors.push(err6);
                              }
                              errors++;
                            }
                            var _valid2 = _errs46 === errors;
                            valid8 = valid8 || _valid2;
                            const _errs48 = errors;
                            if (data16 !== null) {
                              const err7 = {
                                instancePath: instancePath + "/restaurant_id",
                                schemaPath:
                                  "#/properties/restaurant_id/anyOf/1/type",
                                keyword: "type",
                                params: { type: "null" },
                                message: "must be null",
                              };
                              if (vErrors === null) {
                                vErrors = [err7];
                              } else {
                                vErrors.push(err7);
                              }
                              errors++;
                            }
                            var _valid2 = _errs48 === errors;
                            valid8 = valid8 || _valid2;
                            if (!valid8) {
                              const err8 = {
                                instancePath: instancePath + "/restaurant_id",
                                schemaPath: "#/properties/restaurant_id/anyOf",
                                keyword: "anyOf",
                                params: {},
                                message: "must match a schema in anyOf",
                              };
                              if (vErrors === null) {
                                vErrors = [err8];
                              } else {
                                vErrors.push(err8);
                              }
                              errors++;
                              validate40.errors = vErrors;
                              return false;
                            } else {
                              errors = _errs45;
                              if (vErrors !== null) {
                                if (_errs45) {
                                  vErrors.length = _errs45;
                                } else {
                                  vErrors = null;
                                }
                              }
                            }
                            var valid0 = _errs44 === errors;
                          } else {
                            var valid0 = true;
                          }
                          if (valid0) {
                            if (data.subtotal_paise !== undefined) {
                              let data17 = data.subtotal_paise;
                              const _errs50 = errors;
                              if (!(
                                typeof data17 == "number" &&
                                !(data17 % 1) &&
                                !isNaN(data17)
                              )) {
                                validate40.errors = [
                                  {
                                    instancePath:
                                      instancePath + "/subtotal_paise",
                                    schemaPath:
                                      "#/properties/subtotal_paise/type",
                                    keyword: "type",
                                    params: { type: "integer" },
                                    message: "must be integer",
                                  },
                                ];
                                return false;
                              }
                              var valid0 = _errs50 === errors;
                            } else {
                              var valid0 = true;
                            }
                            if (valid0) {
                              if (data.total_paise !== undefined) {
                                let data18 = data.total_paise;
                                const _errs52 = errors;
                                if (!(
                                  typeof data18 == "number" &&
                                  !(data18 % 1) &&
                                  !isNaN(data18)
                                )) {
                                  validate40.errors = [
                                    {
                                      instancePath:
                                        instancePath + "/total_paise",
                                      schemaPath:
                                        "#/properties/total_paise/type",
                                      keyword: "type",
                                      params: { type: "integer" },
                                      message: "must be integer",
                                    },
                                  ];
                                  return false;
                                }
                                var valid0 = _errs52 === errors;
                              } else {
                                var valid0 = true;
                              }
                            }
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate40.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate40.errors = vErrors;
  return errors === 0;
}
validate40.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate39(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate39.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (data.cart === undefined && (missing0 = "cart")) {
        validate39.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(key0 === "cart")) {
            validate39.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.cart !== undefined) {
            if (
              !validate40(data.cart, {
                instancePath: instancePath + "/cart",
                parentData: data,
                parentDataProperty: "cart",
                rootData,
                dynamicAnchors,
              })
            ) {
              vErrors =
                vErrors === null
                  ? validate40.errors
                  : vErrors.concat(validate40.errors);
              errors = vErrors.length;
            }
          }
        }
      }
    } else {
      validate39.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate39.errors = vErrors;
  return errors === 0;
}
validate39.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate38(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate38.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate38.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate38.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate38.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              const _errs4 = errors;
              if (
                !validate39(data.payload, {
                  instancePath: instancePath + "/payload",
                  parentData: data,
                  parentDataProperty: "payload",
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate39.errors
                    : vErrors.concat(validate39.errors);
                errors = vErrors.length;
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data2 = data.seq;
                const _errs5 = errors;
                if (!(
                  typeof data2 == "number" &&
                  !(data2 % 1) &&
                  !isNaN(data2)
                )) {
                  validate38.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs5) {
                  if (typeof data2 == "number") {
                    if (data2 < 1 || isNaN(data2)) {
                      validate38.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs5 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs7 = errors;
                  if (errors === _errs7) {
                    if (errors === _errs7) {
                      if (!(typeof data.turn_id === "string")) {
                        validate38.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs7 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data4 = data.type;
                    const _errs9 = errors;
                    if (typeof data4 !== "string") {
                      validate38.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("cart_updated" !== data4) {
                      validate38.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "cart_updated" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs9 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate38.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate38.errors = vErrors;
  return errors === 0;
}
validate38.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema55 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/ReviewRequired" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "review_required", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "ReviewRequiredEvent",
  type: "object",
};
const schema56 = {
  additionalProperties: false,
  properties: {
    address: { $ref: "#/components/schemas/ReviewAddress" },
    cart: { $ref: "#/components/schemas/Cart" },
    delivery_window: {
      anyOf: [{ $ref: "#/components/schemas/Window" }, { type: "null" }],
    },
    destination_label: { title: "Destination Label", type: "string" },
    display_ref: { title: "Display Ref", type: "string" },
    expires_at: { format: "date-time", title: "Expires At", type: "string" },
    order_at: {
      anyOf: [{ format: "date-time", type: "string" }, { type: "null" }],
      default: null,
      title: "Order At",
    },
    step: { enum: ["review", "high_value"], title: "Step", type: "string" },
  },
  required: [
    "display_ref",
    "step",
    "cart",
    "address",
    "destination_label",
    "expires_at",
    "delivery_window",
  ],
  title: "ReviewRequired",
  type: "object",
};
const schema57 = {
  additionalProperties: false,
  properties: {
    city: { title: "City", type: "string" },
    label: { title: "Label", type: "string" },
    locality: { title: "Locality", type: "string" },
    street: { title: "Street", type: "string" },
  },
  required: ["label", "street", "locality", "city"],
  title: "ReviewAddress",
  type: "object",
};
const schema58 = {
  additionalProperties: false,
  properties: {
    end: { format: "date-time", title: "End", type: "string" },
    start: { format: "date-time", title: "Start", type: "string" },
  },
  required: ["start", "end"],
  title: "Window",
  type: "object",
};
function validate47(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate47.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.display_ref === undefined && (missing0 = "display_ref")) ||
        (data.step === undefined && (missing0 = "step")) ||
        (data.cart === undefined && (missing0 = "cart")) ||
        (data.address === undefined && (missing0 = "address")) ||
        (data.destination_label === undefined &&
          (missing0 = "destination_label")) ||
        (data.expires_at === undefined && (missing0 = "expires_at")) ||
        (data.delivery_window === undefined && (missing0 = "delivery_window"))
      ) {
        validate47.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "address" ||
            key0 === "cart" ||
            key0 === "delivery_window" ||
            key0 === "destination_label" ||
            key0 === "display_ref" ||
            key0 === "expires_at" ||
            key0 === "order_at" ||
            key0 === "step"
          )) {
            validate47.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.address !== undefined) {
            let data0 = data.address;
            const _errs2 = errors;
            const _errs3 = errors;
            if (errors === _errs3) {
              if (data0 && typeof data0 == "object" && !Array.isArray(data0)) {
                let missing1;
                if (
                  (data0.label === undefined && (missing1 = "label")) ||
                  (data0.street === undefined && (missing1 = "street")) ||
                  (data0.locality === undefined && (missing1 = "locality")) ||
                  (data0.city === undefined && (missing1 = "city"))
                ) {
                  validate47.errors = [
                    {
                      instancePath: instancePath + "/address",
                      schemaPath: "#/components/schemas/ReviewAddress/required",
                      keyword: "required",
                      params: { missingProperty: missing1 },
                      message: "must have required property '" + missing1 + "'",
                    },
                  ];
                  return false;
                } else {
                  const _errs5 = errors;
                  for (const key1 in data0) {
                    if (!(
                      key1 === "city" ||
                      key1 === "label" ||
                      key1 === "locality" ||
                      key1 === "street"
                    )) {
                      validate47.errors = [
                        {
                          instancePath: instancePath + "/address",
                          schemaPath:
                            "#/components/schemas/ReviewAddress/additionalProperties",
                          keyword: "additionalProperties",
                          params: { additionalProperty: key1 },
                          message: "must NOT have additional properties",
                        },
                      ];
                      return false;
                      break;
                    }
                  }
                  if (_errs5 === errors) {
                    if (data0.city !== undefined) {
                      const _errs6 = errors;
                      if (typeof data0.city !== "string") {
                        validate47.errors = [
                          {
                            instancePath: instancePath + "/address/city",
                            schemaPath:
                              "#/components/schemas/ReviewAddress/properties/city/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                      var valid2 = _errs6 === errors;
                    } else {
                      var valid2 = true;
                    }
                    if (valid2) {
                      if (data0.label !== undefined) {
                        const _errs8 = errors;
                        if (typeof data0.label !== "string") {
                          validate47.errors = [
                            {
                              instancePath: instancePath + "/address/label",
                              schemaPath:
                                "#/components/schemas/ReviewAddress/properties/label/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            },
                          ];
                          return false;
                        }
                        var valid2 = _errs8 === errors;
                      } else {
                        var valid2 = true;
                      }
                      if (valid2) {
                        if (data0.locality !== undefined) {
                          const _errs10 = errors;
                          if (typeof data0.locality !== "string") {
                            validate47.errors = [
                              {
                                instancePath:
                                  instancePath + "/address/locality",
                                schemaPath:
                                  "#/components/schemas/ReviewAddress/properties/locality/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          var valid2 = _errs10 === errors;
                        } else {
                          var valid2 = true;
                        }
                        if (valid2) {
                          if (data0.street !== undefined) {
                            const _errs12 = errors;
                            if (typeof data0.street !== "string") {
                              validate47.errors = [
                                {
                                  instancePath:
                                    instancePath + "/address/street",
                                  schemaPath:
                                    "#/components/schemas/ReviewAddress/properties/street/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                },
                              ];
                              return false;
                            }
                            var valid2 = _errs12 === errors;
                          } else {
                            var valid2 = true;
                          }
                        }
                      }
                    }
                  }
                }
              } else {
                validate47.errors = [
                  {
                    instancePath: instancePath + "/address",
                    schemaPath: "#/components/schemas/ReviewAddress/type",
                    keyword: "type",
                    params: { type: "object" },
                    message: "must be object",
                  },
                ];
                return false;
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.cart !== undefined) {
              const _errs14 = errors;
              if (
                !validate40(data.cart, {
                  instancePath: instancePath + "/cart",
                  parentData: data,
                  parentDataProperty: "cart",
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate40.errors
                    : vErrors.concat(validate40.errors);
                errors = vErrors.length;
              }
              var valid0 = _errs14 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.delivery_window !== undefined) {
                let data6 = data.delivery_window;
                const _errs15 = errors;
                const _errs16 = errors;
                let valid3 = false;
                const _errs17 = errors;
                const _errs18 = errors;
                if (errors === _errs18) {
                  if (
                    data6 &&
                    typeof data6 == "object" &&
                    !Array.isArray(data6)
                  ) {
                    let missing2;
                    if (
                      (data6.start === undefined && (missing2 = "start")) ||
                      (data6.end === undefined && (missing2 = "end"))
                    ) {
                      const err0 = {
                        instancePath: instancePath + "/delivery_window",
                        schemaPath: "#/components/schemas/Window/required",
                        keyword: "required",
                        params: { missingProperty: missing2 },
                        message:
                          "must have required property '" + missing2 + "'",
                      };
                      if (vErrors === null) {
                        vErrors = [err0];
                      } else {
                        vErrors.push(err0);
                      }
                      errors++;
                    } else {
                      const _errs20 = errors;
                      for (const key2 in data6) {
                        if (!(key2 === "end" || key2 === "start")) {
                          const err1 = {
                            instancePath: instancePath + "/delivery_window",
                            schemaPath:
                              "#/components/schemas/Window/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key2 },
                            message: "must NOT have additional properties",
                          };
                          if (vErrors === null) {
                            vErrors = [err1];
                          } else {
                            vErrors.push(err1);
                          }
                          errors++;
                          break;
                        }
                      }
                      if (_errs20 === errors) {
                        if (data6.end !== undefined) {
                          const _errs21 = errors;
                          if (errors === _errs21) {
                            if (errors === _errs21) {
                              if (!(typeof data6.end === "string")) {
                                const err2 = {
                                  instancePath:
                                    instancePath + "/delivery_window/end",
                                  schemaPath:
                                    "#/components/schemas/Window/properties/end/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                };
                                if (vErrors === null) {
                                  vErrors = [err2];
                                } else {
                                  vErrors.push(err2);
                                }
                                errors++;
                              }
                            }
                          }
                          var valid5 = _errs21 === errors;
                        } else {
                          var valid5 = true;
                        }
                        if (valid5) {
                          if (data6.start !== undefined) {
                            const _errs23 = errors;
                            if (errors === _errs23) {
                              if (errors === _errs23) {
                                if (!(typeof data6.start === "string")) {
                                  const err3 = {
                                    instancePath:
                                      instancePath + "/delivery_window/start",
                                    schemaPath:
                                      "#/components/schemas/Window/properties/start/type",
                                    keyword: "type",
                                    params: { type: "string" },
                                    message: "must be string",
                                  };
                                  if (vErrors === null) {
                                    vErrors = [err3];
                                  } else {
                                    vErrors.push(err3);
                                  }
                                  errors++;
                                }
                              }
                            }
                            var valid5 = _errs23 === errors;
                          } else {
                            var valid5 = true;
                          }
                        }
                      }
                    }
                  } else {
                    const err4 = {
                      instancePath: instancePath + "/delivery_window",
                      schemaPath: "#/components/schemas/Window/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    };
                    if (vErrors === null) {
                      vErrors = [err4];
                    } else {
                      vErrors.push(err4);
                    }
                    errors++;
                  }
                }
                var _valid0 = _errs17 === errors;
                valid3 = valid3 || _valid0;
                const _errs25 = errors;
                if (data6 !== null) {
                  const err5 = {
                    instancePath: instancePath + "/delivery_window",
                    schemaPath: "#/properties/delivery_window/anyOf/1/type",
                    keyword: "type",
                    params: { type: "null" },
                    message: "must be null",
                  };
                  if (vErrors === null) {
                    vErrors = [err5];
                  } else {
                    vErrors.push(err5);
                  }
                  errors++;
                }
                var _valid0 = _errs25 === errors;
                valid3 = valid3 || _valid0;
                if (!valid3) {
                  const err6 = {
                    instancePath: instancePath + "/delivery_window",
                    schemaPath: "#/properties/delivery_window/anyOf",
                    keyword: "anyOf",
                    params: {},
                    message: "must match a schema in anyOf",
                  };
                  if (vErrors === null) {
                    vErrors = [err6];
                  } else {
                    vErrors.push(err6);
                  }
                  errors++;
                  validate47.errors = vErrors;
                  return false;
                } else {
                  errors = _errs16;
                  if (vErrors !== null) {
                    if (_errs16) {
                      vErrors.length = _errs16;
                    } else {
                      vErrors = null;
                    }
                  }
                }
                var valid0 = _errs15 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.destination_label !== undefined) {
                  const _errs27 = errors;
                  if (typeof data.destination_label !== "string") {
                    validate47.errors = [
                      {
                        instancePath: instancePath + "/destination_label",
                        schemaPath: "#/properties/destination_label/type",
                        keyword: "type",
                        params: { type: "string" },
                        message: "must be string",
                      },
                    ];
                    return false;
                  }
                  var valid0 = _errs27 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.display_ref !== undefined) {
                    const _errs29 = errors;
                    if (typeof data.display_ref !== "string") {
                      validate47.errors = [
                        {
                          instancePath: instancePath + "/display_ref",
                          schemaPath: "#/properties/display_ref/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs29 === errors;
                  } else {
                    var valid0 = true;
                  }
                  if (valid0) {
                    if (data.expires_at !== undefined) {
                      const _errs31 = errors;
                      if (errors === _errs31) {
                        if (errors === _errs31) {
                          if (!(typeof data.expires_at === "string")) {
                            validate47.errors = [
                              {
                                instancePath: instancePath + "/expires_at",
                                schemaPath: "#/properties/expires_at/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                        }
                      }
                      var valid0 = _errs31 === errors;
                    } else {
                      var valid0 = true;
                    }
                    if (valid0) {
                      if (data.order_at !== undefined) {
                        let data12 = data.order_at;
                        const _errs33 = errors;
                        const _errs34 = errors;
                        let valid6 = false;
                        const _errs35 = errors;
                        if (errors === _errs35) {
                          if (errors === _errs35) {
                            if (!(typeof data12 === "string")) {
                              const err7 = {
                                instancePath: instancePath + "/order_at",
                                schemaPath:
                                  "#/properties/order_at/anyOf/0/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              };
                              if (vErrors === null) {
                                vErrors = [err7];
                              } else {
                                vErrors.push(err7);
                              }
                              errors++;
                            }
                          }
                        }
                        var _valid1 = _errs35 === errors;
                        valid6 = valid6 || _valid1;
                        const _errs37 = errors;
                        if (data12 !== null) {
                          const err8 = {
                            instancePath: instancePath + "/order_at",
                            schemaPath: "#/properties/order_at/anyOf/1/type",
                            keyword: "type",
                            params: { type: "null" },
                            message: "must be null",
                          };
                          if (vErrors === null) {
                            vErrors = [err8];
                          } else {
                            vErrors.push(err8);
                          }
                          errors++;
                        }
                        var _valid1 = _errs37 === errors;
                        valid6 = valid6 || _valid1;
                        if (!valid6) {
                          const err9 = {
                            instancePath: instancePath + "/order_at",
                            schemaPath: "#/properties/order_at/anyOf",
                            keyword: "anyOf",
                            params: {},
                            message: "must match a schema in anyOf",
                          };
                          if (vErrors === null) {
                            vErrors = [err9];
                          } else {
                            vErrors.push(err9);
                          }
                          errors++;
                          validate47.errors = vErrors;
                          return false;
                        } else {
                          errors = _errs34;
                          if (vErrors !== null) {
                            if (_errs34) {
                              vErrors.length = _errs34;
                            } else {
                              vErrors = null;
                            }
                          }
                        }
                        var valid0 = _errs33 === errors;
                      } else {
                        var valid0 = true;
                      }
                      if (valid0) {
                        if (data.step !== undefined) {
                          let data13 = data.step;
                          const _errs39 = errors;
                          if (typeof data13 !== "string") {
                            validate47.errors = [
                              {
                                instancePath: instancePath + "/step",
                                schemaPath: "#/properties/step/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          if (!(
                            data13 === "review" || data13 === "high_value"
                          )) {
                            validate47.errors = [
                              {
                                instancePath: instancePath + "/step",
                                schemaPath: "#/properties/step/enum",
                                keyword: "enum",
                                params: {
                                  allowedValues: schema56.properties.step.enum,
                                },
                                message:
                                  "must be equal to one of the allowed values",
                              },
                            ];
                            return false;
                          }
                          var valid0 = _errs39 === errors;
                        } else {
                          var valid0 = true;
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate47.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate47.errors = vErrors;
  return errors === 0;
}
validate47.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate46(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate46.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate46.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate46.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate46.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              const _errs4 = errors;
              if (
                !validate47(data.payload, {
                  instancePath: instancePath + "/payload",
                  parentData: data,
                  parentDataProperty: "payload",
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate47.errors
                    : vErrors.concat(validate47.errors);
                errors = vErrors.length;
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data2 = data.seq;
                const _errs5 = errors;
                if (!(
                  typeof data2 == "number" &&
                  !(data2 % 1) &&
                  !isNaN(data2)
                )) {
                  validate46.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs5) {
                  if (typeof data2 == "number") {
                    if (data2 < 1 || isNaN(data2)) {
                      validate46.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs5 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs7 = errors;
                  if (errors === _errs7) {
                    if (errors === _errs7) {
                      if (!(typeof data.turn_id === "string")) {
                        validate46.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs7 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data4 = data.type;
                    const _errs9 = errors;
                    if (typeof data4 !== "string") {
                      validate46.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("review_required" !== data4) {
                      validate46.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "review_required" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs9 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate46.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate46.errors = vErrors;
  return errors === 0;
}
validate46.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema59 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/OrderUpdated" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "order_updated", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "OrderUpdatedEvent",
  type: "object",
};
const schema60 = {
  additionalProperties: false,
  properties: { order: { $ref: "#/components/schemas/Order" } },
  required: ["order"],
  title: "OrderUpdated",
  type: "object",
};
const schema61 = {
  additionalProperties: false,
  properties: {
    can_cancel: { title: "Can Cancel", type: "boolean" },
    created_at: { format: "date-time", title: "Created At", type: "string" },
    delivery_window: {
      anyOf: [{ $ref: "#/components/schemas/Window" }, { type: "null" }],
    },
    items: {
      items: { $ref: "#/components/schemas/CartLine" },
      title: "Items",
      type: "array",
    },
    order_id: { title: "Order Id", type: "string" },
    placed_at: {
      anyOf: [{ format: "date-time", type: "string" }, { type: "null" }],
      title: "Placed At",
    },
    restaurant_id: { title: "Restaurant Id", type: "string" },
    scheduled_for: {
      anyOf: [{ format: "date-time", type: "string" }, { type: "null" }],
      title: "Scheduled For",
    },
    status: { $ref: "#/components/schemas/OrderStatus" },
    total_paise: { title: "Total Paise", type: "integer" },
    updated_at: { format: "date-time", title: "Updated At", type: "string" },
  },
  required: [
    "order_id",
    "restaurant_id",
    "items",
    "total_paise",
    "status",
    "created_at",
    "updated_at",
    "placed_at",
    "delivery_window",
    "can_cancel",
  ],
  title: "Order",
  type: "object",
};
const schema64 = {
  enum: [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
    "CANCELLED",
    "SCHEDULED",
    "ACTION_REQUIRED",
  ],
  title: "OrderStatus",
  type: "string",
};
function validate53(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate53.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.order_id === undefined && (missing0 = "order_id")) ||
        (data.restaurant_id === undefined && (missing0 = "restaurant_id")) ||
        (data.items === undefined && (missing0 = "items")) ||
        (data.total_paise === undefined && (missing0 = "total_paise")) ||
        (data.status === undefined && (missing0 = "status")) ||
        (data.created_at === undefined && (missing0 = "created_at")) ||
        (data.updated_at === undefined && (missing0 = "updated_at")) ||
        (data.placed_at === undefined && (missing0 = "placed_at")) ||
        (data.delivery_window === undefined &&
          (missing0 = "delivery_window")) ||
        (data.can_cancel === undefined && (missing0 = "can_cancel"))
      ) {
        validate53.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!func1.call(schema61.properties, key0)) {
            validate53.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.can_cancel !== undefined) {
            const _errs2 = errors;
            if (typeof data.can_cancel !== "boolean") {
              validate53.errors = [
                {
                  instancePath: instancePath + "/can_cancel",
                  schemaPath: "#/properties/can_cancel/type",
                  keyword: "type",
                  params: { type: "boolean" },
                  message: "must be boolean",
                },
              ];
              return false;
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.created_at !== undefined) {
              const _errs4 = errors;
              if (errors === _errs4) {
                if (errors === _errs4) {
                  if (!(typeof data.created_at === "string")) {
                    validate53.errors = [
                      {
                        instancePath: instancePath + "/created_at",
                        schemaPath: "#/properties/created_at/type",
                        keyword: "type",
                        params: { type: "string" },
                        message: "must be string",
                      },
                    ];
                    return false;
                  }
                }
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.delivery_window !== undefined) {
                let data2 = data.delivery_window;
                const _errs6 = errors;
                const _errs7 = errors;
                let valid1 = false;
                const _errs8 = errors;
                const _errs9 = errors;
                if (errors === _errs9) {
                  if (
                    data2 &&
                    typeof data2 == "object" &&
                    !Array.isArray(data2)
                  ) {
                    let missing1;
                    if (
                      (data2.start === undefined && (missing1 = "start")) ||
                      (data2.end === undefined && (missing1 = "end"))
                    ) {
                      const err0 = {
                        instancePath: instancePath + "/delivery_window",
                        schemaPath: "#/components/schemas/Window/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      };
                      if (vErrors === null) {
                        vErrors = [err0];
                      } else {
                        vErrors.push(err0);
                      }
                      errors++;
                    } else {
                      const _errs11 = errors;
                      for (const key1 in data2) {
                        if (!(key1 === "end" || key1 === "start")) {
                          const err1 = {
                            instancePath: instancePath + "/delivery_window",
                            schemaPath:
                              "#/components/schemas/Window/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          };
                          if (vErrors === null) {
                            vErrors = [err1];
                          } else {
                            vErrors.push(err1);
                          }
                          errors++;
                          break;
                        }
                      }
                      if (_errs11 === errors) {
                        if (data2.end !== undefined) {
                          const _errs12 = errors;
                          if (errors === _errs12) {
                            if (errors === _errs12) {
                              if (!(typeof data2.end === "string")) {
                                const err2 = {
                                  instancePath:
                                    instancePath + "/delivery_window/end",
                                  schemaPath:
                                    "#/components/schemas/Window/properties/end/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                };
                                if (vErrors === null) {
                                  vErrors = [err2];
                                } else {
                                  vErrors.push(err2);
                                }
                                errors++;
                              }
                            }
                          }
                          var valid3 = _errs12 === errors;
                        } else {
                          var valid3 = true;
                        }
                        if (valid3) {
                          if (data2.start !== undefined) {
                            const _errs14 = errors;
                            if (errors === _errs14) {
                              if (errors === _errs14) {
                                if (!(typeof data2.start === "string")) {
                                  const err3 = {
                                    instancePath:
                                      instancePath + "/delivery_window/start",
                                    schemaPath:
                                      "#/components/schemas/Window/properties/start/type",
                                    keyword: "type",
                                    params: { type: "string" },
                                    message: "must be string",
                                  };
                                  if (vErrors === null) {
                                    vErrors = [err3];
                                  } else {
                                    vErrors.push(err3);
                                  }
                                  errors++;
                                }
                              }
                            }
                            var valid3 = _errs14 === errors;
                          } else {
                            var valid3 = true;
                          }
                        }
                      }
                    }
                  } else {
                    const err4 = {
                      instancePath: instancePath + "/delivery_window",
                      schemaPath: "#/components/schemas/Window/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    };
                    if (vErrors === null) {
                      vErrors = [err4];
                    } else {
                      vErrors.push(err4);
                    }
                    errors++;
                  }
                }
                var _valid0 = _errs8 === errors;
                valid1 = valid1 || _valid0;
                const _errs16 = errors;
                if (data2 !== null) {
                  const err5 = {
                    instancePath: instancePath + "/delivery_window",
                    schemaPath: "#/properties/delivery_window/anyOf/1/type",
                    keyword: "type",
                    params: { type: "null" },
                    message: "must be null",
                  };
                  if (vErrors === null) {
                    vErrors = [err5];
                  } else {
                    vErrors.push(err5);
                  }
                  errors++;
                }
                var _valid0 = _errs16 === errors;
                valid1 = valid1 || _valid0;
                if (!valid1) {
                  const err6 = {
                    instancePath: instancePath + "/delivery_window",
                    schemaPath: "#/properties/delivery_window/anyOf",
                    keyword: "anyOf",
                    params: {},
                    message: "must match a schema in anyOf",
                  };
                  if (vErrors === null) {
                    vErrors = [err6];
                  } else {
                    vErrors.push(err6);
                  }
                  errors++;
                  validate53.errors = vErrors;
                  return false;
                } else {
                  errors = _errs7;
                  if (vErrors !== null) {
                    if (_errs7) {
                      vErrors.length = _errs7;
                    } else {
                      vErrors = null;
                    }
                  }
                }
                var valid0 = _errs6 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.items !== undefined) {
                  let data5 = data.items;
                  const _errs18 = errors;
                  if (errors === _errs18) {
                    if (Array.isArray(data5)) {
                      var valid4 = true;
                      const len0 = data5.length;
                      for (let i0 = 0; i0 < len0; i0++) {
                        let data6 = data5[i0];
                        const _errs20 = errors;
                        const _errs21 = errors;
                        if (errors === _errs21) {
                          if (
                            data6 &&
                            typeof data6 == "object" &&
                            !Array.isArray(data6)
                          ) {
                            let missing2;
                            if (
                              (data6.dish_id === undefined &&
                                (missing2 = "dish_id")) ||
                              (data6.name === undefined &&
                                (missing2 = "name")) ||
                              (data6.quantity === undefined &&
                                (missing2 = "quantity")) ||
                              (data6.unit_price_paise === undefined &&
                                (missing2 = "unit_price_paise")) ||
                              (data6.line_total_paise === undefined &&
                                (missing2 = "line_total_paise"))
                            ) {
                              validate53.errors = [
                                {
                                  instancePath: instancePath + "/items/" + i0,
                                  schemaPath:
                                    "#/components/schemas/CartLine/required",
                                  keyword: "required",
                                  params: { missingProperty: missing2 },
                                  message:
                                    "must have required property '" +
                                    missing2 +
                                    "'",
                                },
                              ];
                              return false;
                            } else {
                              const _errs23 = errors;
                              for (const key2 in data6) {
                                if (!(
                                  key2 === "diner_membership_id" ||
                                  key2 === "dish_id" ||
                                  key2 === "line_total_paise" ||
                                  key2 === "name" ||
                                  key2 === "quantity" ||
                                  key2 === "unit_price_paise"
                                )) {
                                  validate53.errors = [
                                    {
                                      instancePath:
                                        instancePath + "/items/" + i0,
                                      schemaPath:
                                        "#/components/schemas/CartLine/additionalProperties",
                                      keyword: "additionalProperties",
                                      params: { additionalProperty: key2 },
                                      message:
                                        "must NOT have additional properties",
                                    },
                                  ];
                                  return false;
                                  break;
                                }
                              }
                              if (_errs23 === errors) {
                                if (data6.diner_membership_id !== undefined) {
                                  let data7 = data6.diner_membership_id;
                                  const _errs24 = errors;
                                  const _errs25 = errors;
                                  let valid7 = false;
                                  const _errs26 = errors;
                                  if (typeof data7 !== "string") {
                                    const err7 = {
                                      instancePath:
                                        instancePath +
                                        "/items/" +
                                        i0 +
                                        "/diner_membership_id",
                                      schemaPath:
                                        "#/components/schemas/CartLine/properties/diner_membership_id/anyOf/0/type",
                                      keyword: "type",
                                      params: { type: "string" },
                                      message: "must be string",
                                    };
                                    if (vErrors === null) {
                                      vErrors = [err7];
                                    } else {
                                      vErrors.push(err7);
                                    }
                                    errors++;
                                  }
                                  var _valid1 = _errs26 === errors;
                                  valid7 = valid7 || _valid1;
                                  const _errs28 = errors;
                                  if (data7 !== null) {
                                    const err8 = {
                                      instancePath:
                                        instancePath +
                                        "/items/" +
                                        i0 +
                                        "/diner_membership_id",
                                      schemaPath:
                                        "#/components/schemas/CartLine/properties/diner_membership_id/anyOf/1/type",
                                      keyword: "type",
                                      params: { type: "null" },
                                      message: "must be null",
                                    };
                                    if (vErrors === null) {
                                      vErrors = [err8];
                                    } else {
                                      vErrors.push(err8);
                                    }
                                    errors++;
                                  }
                                  var _valid1 = _errs28 === errors;
                                  valid7 = valid7 || _valid1;
                                  if (!valid7) {
                                    const err9 = {
                                      instancePath:
                                        instancePath +
                                        "/items/" +
                                        i0 +
                                        "/diner_membership_id",
                                      schemaPath:
                                        "#/components/schemas/CartLine/properties/diner_membership_id/anyOf",
                                      keyword: "anyOf",
                                      params: {},
                                      message: "must match a schema in anyOf",
                                    };
                                    if (vErrors === null) {
                                      vErrors = [err9];
                                    } else {
                                      vErrors.push(err9);
                                    }
                                    errors++;
                                    validate53.errors = vErrors;
                                    return false;
                                  } else {
                                    errors = _errs25;
                                    if (vErrors !== null) {
                                      if (_errs25) {
                                        vErrors.length = _errs25;
                                      } else {
                                        vErrors = null;
                                      }
                                    }
                                  }
                                  var valid6 = _errs24 === errors;
                                } else {
                                  var valid6 = true;
                                }
                                if (valid6) {
                                  if (data6.dish_id !== undefined) {
                                    const _errs30 = errors;
                                    if (typeof data6.dish_id !== "string") {
                                      validate53.errors = [
                                        {
                                          instancePath:
                                            instancePath +
                                            "/items/" +
                                            i0 +
                                            "/dish_id",
                                          schemaPath:
                                            "#/components/schemas/CartLine/properties/dish_id/type",
                                          keyword: "type",
                                          params: { type: "string" },
                                          message: "must be string",
                                        },
                                      ];
                                      return false;
                                    }
                                    var valid6 = _errs30 === errors;
                                  } else {
                                    var valid6 = true;
                                  }
                                  if (valid6) {
                                    if (data6.line_total_paise !== undefined) {
                                      let data9 = data6.line_total_paise;
                                      const _errs32 = errors;
                                      if (!(
                                        typeof data9 == "number" &&
                                        !(data9 % 1) &&
                                        !isNaN(data9)
                                      )) {
                                        validate53.errors = [
                                          {
                                            instancePath:
                                              instancePath +
                                              "/items/" +
                                              i0 +
                                              "/line_total_paise",
                                            schemaPath:
                                              "#/components/schemas/CartLine/properties/line_total_paise/type",
                                            keyword: "type",
                                            params: { type: "integer" },
                                            message: "must be integer",
                                          },
                                        ];
                                        return false;
                                      }
                                      var valid6 = _errs32 === errors;
                                    } else {
                                      var valid6 = true;
                                    }
                                    if (valid6) {
                                      if (data6.name !== undefined) {
                                        const _errs34 = errors;
                                        if (typeof data6.name !== "string") {
                                          validate53.errors = [
                                            {
                                              instancePath:
                                                instancePath +
                                                "/items/" +
                                                i0 +
                                                "/name",
                                              schemaPath:
                                                "#/components/schemas/CartLine/properties/name/type",
                                              keyword: "type",
                                              params: { type: "string" },
                                              message: "must be string",
                                            },
                                          ];
                                          return false;
                                        }
                                        var valid6 = _errs34 === errors;
                                      } else {
                                        var valid6 = true;
                                      }
                                      if (valid6) {
                                        if (data6.quantity !== undefined) {
                                          let data11 = data6.quantity;
                                          const _errs36 = errors;
                                          if (!(
                                            typeof data11 == "number" &&
                                            !(data11 % 1) &&
                                            !isNaN(data11)
                                          )) {
                                            validate53.errors = [
                                              {
                                                instancePath:
                                                  instancePath +
                                                  "/items/" +
                                                  i0 +
                                                  "/quantity",
                                                schemaPath:
                                                  "#/components/schemas/CartLine/properties/quantity/type",
                                                keyword: "type",
                                                params: { type: "integer" },
                                                message: "must be integer",
                                              },
                                            ];
                                            return false;
                                          }
                                          var valid6 = _errs36 === errors;
                                        } else {
                                          var valid6 = true;
                                        }
                                        if (valid6) {
                                          if (
                                            data6.unit_price_paise !== undefined
                                          ) {
                                            let data12 = data6.unit_price_paise;
                                            const _errs38 = errors;
                                            if (!(
                                              typeof data12 == "number" &&
                                              !(data12 % 1) &&
                                              !isNaN(data12)
                                            )) {
                                              validate53.errors = [
                                                {
                                                  instancePath:
                                                    instancePath +
                                                    "/items/" +
                                                    i0 +
                                                    "/unit_price_paise",
                                                  schemaPath:
                                                    "#/components/schemas/CartLine/properties/unit_price_paise/type",
                                                  keyword: "type",
                                                  params: { type: "integer" },
                                                  message: "must be integer",
                                                },
                                              ];
                                              return false;
                                            }
                                            var valid6 = _errs38 === errors;
                                          } else {
                                            var valid6 = true;
                                          }
                                        }
                                      }
                                    }
                                  }
                                }
                              }
                            }
                          } else {
                            validate53.errors = [
                              {
                                instancePath: instancePath + "/items/" + i0,
                                schemaPath:
                                  "#/components/schemas/CartLine/type",
                                keyword: "type",
                                params: { type: "object" },
                                message: "must be object",
                              },
                            ];
                            return false;
                          }
                        }
                        var valid4 = _errs20 === errors;
                        if (!valid4) {
                          break;
                        }
                      }
                    } else {
                      validate53.errors = [
                        {
                          instancePath: instancePath + "/items",
                          schemaPath: "#/properties/items/type",
                          keyword: "type",
                          params: { type: "array" },
                          message: "must be array",
                        },
                      ];
                      return false;
                    }
                  }
                  var valid0 = _errs18 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.order_id !== undefined) {
                    const _errs40 = errors;
                    if (typeof data.order_id !== "string") {
                      validate53.errors = [
                        {
                          instancePath: instancePath + "/order_id",
                          schemaPath: "#/properties/order_id/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs40 === errors;
                  } else {
                    var valid0 = true;
                  }
                  if (valid0) {
                    if (data.placed_at !== undefined) {
                      let data14 = data.placed_at;
                      const _errs42 = errors;
                      const _errs43 = errors;
                      let valid8 = false;
                      const _errs44 = errors;
                      if (errors === _errs44) {
                        if (errors === _errs44) {
                          if (!(typeof data14 === "string")) {
                            const err10 = {
                              instancePath: instancePath + "/placed_at",
                              schemaPath: "#/properties/placed_at/anyOf/0/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            };
                            if (vErrors === null) {
                              vErrors = [err10];
                            } else {
                              vErrors.push(err10);
                            }
                            errors++;
                          }
                        }
                      }
                      var _valid2 = _errs44 === errors;
                      valid8 = valid8 || _valid2;
                      const _errs46 = errors;
                      if (data14 !== null) {
                        const err11 = {
                          instancePath: instancePath + "/placed_at",
                          schemaPath: "#/properties/placed_at/anyOf/1/type",
                          keyword: "type",
                          params: { type: "null" },
                          message: "must be null",
                        };
                        if (vErrors === null) {
                          vErrors = [err11];
                        } else {
                          vErrors.push(err11);
                        }
                        errors++;
                      }
                      var _valid2 = _errs46 === errors;
                      valid8 = valid8 || _valid2;
                      if (!valid8) {
                        const err12 = {
                          instancePath: instancePath + "/placed_at",
                          schemaPath: "#/properties/placed_at/anyOf",
                          keyword: "anyOf",
                          params: {},
                          message: "must match a schema in anyOf",
                        };
                        if (vErrors === null) {
                          vErrors = [err12];
                        } else {
                          vErrors.push(err12);
                        }
                        errors++;
                        validate53.errors = vErrors;
                        return false;
                      } else {
                        errors = _errs43;
                        if (vErrors !== null) {
                          if (_errs43) {
                            vErrors.length = _errs43;
                          } else {
                            vErrors = null;
                          }
                        }
                      }
                      var valid0 = _errs42 === errors;
                    } else {
                      var valid0 = true;
                    }
                    if (valid0) {
                      if (data.restaurant_id !== undefined) {
                        const _errs48 = errors;
                        if (typeof data.restaurant_id !== "string") {
                          validate53.errors = [
                            {
                              instancePath: instancePath + "/restaurant_id",
                              schemaPath: "#/properties/restaurant_id/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            },
                          ];
                          return false;
                        }
                        var valid0 = _errs48 === errors;
                      } else {
                        var valid0 = true;
                      }
                      if (valid0) {
                        if (data.scheduled_for !== undefined) {
                          let data16 = data.scheduled_for;
                          const _errs50 = errors;
                          const _errs51 = errors;
                          let valid9 = false;
                          const _errs52 = errors;
                          if (errors === _errs52) {
                            if (errors === _errs52) {
                              if (!(typeof data16 === "string")) {
                                const err13 = {
                                  instancePath: instancePath + "/scheduled_for",
                                  schemaPath:
                                    "#/properties/scheduled_for/anyOf/0/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                };
                                if (vErrors === null) {
                                  vErrors = [err13];
                                } else {
                                  vErrors.push(err13);
                                }
                                errors++;
                              }
                            }
                          }
                          var _valid3 = _errs52 === errors;
                          valid9 = valid9 || _valid3;
                          const _errs54 = errors;
                          if (data16 !== null) {
                            const err14 = {
                              instancePath: instancePath + "/scheduled_for",
                              schemaPath:
                                "#/properties/scheduled_for/anyOf/1/type",
                              keyword: "type",
                              params: { type: "null" },
                              message: "must be null",
                            };
                            if (vErrors === null) {
                              vErrors = [err14];
                            } else {
                              vErrors.push(err14);
                            }
                            errors++;
                          }
                          var _valid3 = _errs54 === errors;
                          valid9 = valid9 || _valid3;
                          if (!valid9) {
                            const err15 = {
                              instancePath: instancePath + "/scheduled_for",
                              schemaPath: "#/properties/scheduled_for/anyOf",
                              keyword: "anyOf",
                              params: {},
                              message: "must match a schema in anyOf",
                            };
                            if (vErrors === null) {
                              vErrors = [err15];
                            } else {
                              vErrors.push(err15);
                            }
                            errors++;
                            validate53.errors = vErrors;
                            return false;
                          } else {
                            errors = _errs51;
                            if (vErrors !== null) {
                              if (_errs51) {
                                vErrors.length = _errs51;
                              } else {
                                vErrors = null;
                              }
                            }
                          }
                          var valid0 = _errs50 === errors;
                        } else {
                          var valid0 = true;
                        }
                        if (valid0) {
                          if (data.status !== undefined) {
                            let data17 = data.status;
                            const _errs56 = errors;
                            if (typeof data17 !== "string") {
                              validate53.errors = [
                                {
                                  instancePath: instancePath + "/status",
                                  schemaPath:
                                    "#/components/schemas/OrderStatus/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                },
                              ];
                              return false;
                            }
                            if (!(
                              data17 === "PLACED" ||
                              data17 === "ACCEPTED" ||
                              data17 === "PREPARING" ||
                              data17 === "OUT_FOR_DELIVERY" ||
                              data17 === "DELIVERED" ||
                              data17 === "CANCELLED" ||
                              data17 === "SCHEDULED" ||
                              data17 === "ACTION_REQUIRED"
                            )) {
                              validate53.errors = [
                                {
                                  instancePath: instancePath + "/status",
                                  schemaPath:
                                    "#/components/schemas/OrderStatus/enum",
                                  keyword: "enum",
                                  params: { allowedValues: schema64.enum },
                                  message:
                                    "must be equal to one of the allowed values",
                                },
                              ];
                              return false;
                            }
                            var valid0 = _errs56 === errors;
                          } else {
                            var valid0 = true;
                          }
                          if (valid0) {
                            if (data.total_paise !== undefined) {
                              let data18 = data.total_paise;
                              const _errs59 = errors;
                              if (!(
                                typeof data18 == "number" &&
                                !(data18 % 1) &&
                                !isNaN(data18)
                              )) {
                                validate53.errors = [
                                  {
                                    instancePath: instancePath + "/total_paise",
                                    schemaPath: "#/properties/total_paise/type",
                                    keyword: "type",
                                    params: { type: "integer" },
                                    message: "must be integer",
                                  },
                                ];
                                return false;
                              }
                              var valid0 = _errs59 === errors;
                            } else {
                              var valid0 = true;
                            }
                            if (valid0) {
                              if (data.updated_at !== undefined) {
                                const _errs61 = errors;
                                if (errors === _errs61) {
                                  if (errors === _errs61) {
                                    if (
                                      !(typeof data.updated_at === "string")
                                    ) {
                                      validate53.errors = [
                                        {
                                          instancePath:
                                            instancePath + "/updated_at",
                                          schemaPath:
                                            "#/properties/updated_at/type",
                                          keyword: "type",
                                          params: { type: "string" },
                                          message: "must be string",
                                        },
                                      ];
                                      return false;
                                    }
                                  }
                                }
                                var valid0 = _errs61 === errors;
                              } else {
                                var valid0 = true;
                              }
                            }
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate53.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate53.errors = vErrors;
  return errors === 0;
}
validate53.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate52(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate52.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (data.order === undefined && (missing0 = "order")) {
        validate52.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(key0 === "order")) {
            validate52.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.order !== undefined) {
            if (
              !validate53(data.order, {
                instancePath: instancePath + "/order",
                parentData: data,
                parentDataProperty: "order",
                rootData,
                dynamicAnchors,
              })
            ) {
              vErrors =
                vErrors === null
                  ? validate53.errors
                  : vErrors.concat(validate53.errors);
              errors = vErrors.length;
            }
          }
        }
      }
    } else {
      validate52.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate52.errors = vErrors;
  return errors === 0;
}
validate52.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate51(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate51.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate51.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate51.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate51.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              const _errs4 = errors;
              if (
                !validate52(data.payload, {
                  instancePath: instancePath + "/payload",
                  parentData: data,
                  parentDataProperty: "payload",
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate52.errors
                    : vErrors.concat(validate52.errors);
                errors = vErrors.length;
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data2 = data.seq;
                const _errs5 = errors;
                if (!(
                  typeof data2 == "number" &&
                  !(data2 % 1) &&
                  !isNaN(data2)
                )) {
                  validate51.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs5) {
                  if (typeof data2 == "number") {
                    if (data2 < 1 || isNaN(data2)) {
                      validate51.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs5 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs7 = errors;
                  if (errors === _errs7) {
                    if (errors === _errs7) {
                      if (!(typeof data.turn_id === "string")) {
                        validate51.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs7 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data4 = data.type;
                    const _errs9 = errors;
                    if (typeof data4 !== "string") {
                      validate51.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("order_updated" !== data4) {
                      validate51.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "order_updated" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs9 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate51.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate51.errors = vErrors;
  return errors === 0;
}
validate51.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema65 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/ReplacementRequired" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "replacement_required", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "ReplacementRequiredEvent",
  type: "object",
};
const schema66 = {
  additionalProperties: false,
  properties: {
    cart_id: { title: "Cart Id", type: "string" },
    expected_cart_version: { title: "Expected Cart Version", type: "integer" },
    expires_at: { format: "date-time", title: "Expires At", type: "string" },
    offer_ref: { title: "Offer Ref", type: "string" },
    restaurant_id: { title: "Restaurant Id", type: "string" },
  },
  required: [
    "offer_ref",
    "cart_id",
    "expected_cart_version",
    "restaurant_id",
    "expires_at",
  ],
  title: "ReplacementRequired",
  type: "object",
};
function validate57(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate57.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate57.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate57.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate57.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              let data1 = data.payload;
              const _errs4 = errors;
              const _errs5 = errors;
              if (errors === _errs5) {
                if (
                  data1 &&
                  typeof data1 == "object" &&
                  !Array.isArray(data1)
                ) {
                  let missing1;
                  if (
                    (data1.offer_ref === undefined &&
                      (missing1 = "offer_ref")) ||
                    (data1.cart_id === undefined && (missing1 = "cart_id")) ||
                    (data1.expected_cart_version === undefined &&
                      (missing1 = "expected_cart_version")) ||
                    (data1.restaurant_id === undefined &&
                      (missing1 = "restaurant_id")) ||
                    (data1.expires_at === undefined &&
                      (missing1 = "expires_at"))
                  ) {
                    validate57.errors = [
                      {
                        instancePath: instancePath + "/payload",
                        schemaPath:
                          "#/components/schemas/ReplacementRequired/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      },
                    ];
                    return false;
                  } else {
                    const _errs7 = errors;
                    for (const key1 in data1) {
                      if (!(
                        key1 === "cart_id" ||
                        key1 === "expected_cart_version" ||
                        key1 === "expires_at" ||
                        key1 === "offer_ref" ||
                        key1 === "restaurant_id"
                      )) {
                        validate57.errors = [
                          {
                            instancePath: instancePath + "/payload",
                            schemaPath:
                              "#/components/schemas/ReplacementRequired/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          },
                        ];
                        return false;
                        break;
                      }
                    }
                    if (_errs7 === errors) {
                      if (data1.cart_id !== undefined) {
                        const _errs8 = errors;
                        if (typeof data1.cart_id !== "string") {
                          validate57.errors = [
                            {
                              instancePath: instancePath + "/payload/cart_id",
                              schemaPath:
                                "#/components/schemas/ReplacementRequired/properties/cart_id/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            },
                          ];
                          return false;
                        }
                        var valid2 = _errs8 === errors;
                      } else {
                        var valid2 = true;
                      }
                      if (valid2) {
                        if (data1.expected_cart_version !== undefined) {
                          let data3 = data1.expected_cart_version;
                          const _errs10 = errors;
                          if (!(
                            typeof data3 == "number" &&
                            !(data3 % 1) &&
                            !isNaN(data3)
                          )) {
                            validate57.errors = [
                              {
                                instancePath:
                                  instancePath +
                                  "/payload/expected_cart_version",
                                schemaPath:
                                  "#/components/schemas/ReplacementRequired/properties/expected_cart_version/type",
                                keyword: "type",
                                params: { type: "integer" },
                                message: "must be integer",
                              },
                            ];
                            return false;
                          }
                          var valid2 = _errs10 === errors;
                        } else {
                          var valid2 = true;
                        }
                        if (valid2) {
                          if (data1.expires_at !== undefined) {
                            const _errs12 = errors;
                            if (errors === _errs12) {
                              if (errors === _errs12) {
                                if (!(typeof data1.expires_at === "string")) {
                                  validate57.errors = [
                                    {
                                      instancePath:
                                        instancePath + "/payload/expires_at",
                                      schemaPath:
                                        "#/components/schemas/ReplacementRequired/properties/expires_at/type",
                                      keyword: "type",
                                      params: { type: "string" },
                                      message: "must be string",
                                    },
                                  ];
                                  return false;
                                }
                              }
                            }
                            var valid2 = _errs12 === errors;
                          } else {
                            var valid2 = true;
                          }
                          if (valid2) {
                            if (data1.offer_ref !== undefined) {
                              const _errs14 = errors;
                              if (typeof data1.offer_ref !== "string") {
                                validate57.errors = [
                                  {
                                    instancePath:
                                      instancePath + "/payload/offer_ref",
                                    schemaPath:
                                      "#/components/schemas/ReplacementRequired/properties/offer_ref/type",
                                    keyword: "type",
                                    params: { type: "string" },
                                    message: "must be string",
                                  },
                                ];
                                return false;
                              }
                              var valid2 = _errs14 === errors;
                            } else {
                              var valid2 = true;
                            }
                            if (valid2) {
                              if (data1.restaurant_id !== undefined) {
                                const _errs16 = errors;
                                if (typeof data1.restaurant_id !== "string") {
                                  validate57.errors = [
                                    {
                                      instancePath:
                                        instancePath + "/payload/restaurant_id",
                                      schemaPath:
                                        "#/components/schemas/ReplacementRequired/properties/restaurant_id/type",
                                      keyword: "type",
                                      params: { type: "string" },
                                      message: "must be string",
                                    },
                                  ];
                                  return false;
                                }
                                var valid2 = _errs16 === errors;
                              } else {
                                var valid2 = true;
                              }
                            }
                          }
                        }
                      }
                    }
                  }
                } else {
                  validate57.errors = [
                    {
                      instancePath: instancePath + "/payload",
                      schemaPath:
                        "#/components/schemas/ReplacementRequired/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    },
                  ];
                  return false;
                }
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data7 = data.seq;
                const _errs18 = errors;
                if (!(
                  typeof data7 == "number" &&
                  !(data7 % 1) &&
                  !isNaN(data7)
                )) {
                  validate57.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs18) {
                  if (typeof data7 == "number") {
                    if (data7 < 1 || isNaN(data7)) {
                      validate57.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs18 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs20 = errors;
                  if (errors === _errs20) {
                    if (errors === _errs20) {
                      if (!(typeof data.turn_id === "string")) {
                        validate57.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs20 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data9 = data.type;
                    const _errs22 = errors;
                    if (typeof data9 !== "string") {
                      validate57.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("replacement_required" !== data9) {
                      validate57.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "replacement_required" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs22 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate57.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate57.errors = vErrors;
  return errors === 0;
}
validate57.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema67 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/StreamError" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "error", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "StreamErrorEvent",
  type: "object",
};
const schema68 = {
  additionalProperties: false,
  properties: {
    error: { $ref: "#/components/schemas/ErrorBody" },
    recoverable: { title: "Recoverable", type: "boolean" },
  },
  required: ["error", "recoverable"],
  title: "StreamError",
  type: "object",
};
const schema69 = {
  additionalProperties: false,
  properties: {
    code: { title: "Code", type: "string" },
    details: {
      anyOf: [{ additionalProperties: true, type: "object" }, { type: "null" }],
      title: "Details",
    },
    message: { title: "Message", type: "string" },
  },
  required: ["code", "message"],
  title: "ErrorBody",
  type: "object",
};
function validate60(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate60.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.error === undefined && (missing0 = "error")) ||
        (data.recoverable === undefined && (missing0 = "recoverable"))
      ) {
        validate60.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(key0 === "error" || key0 === "recoverable")) {
            validate60.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.error !== undefined) {
            let data0 = data.error;
            const _errs2 = errors;
            const _errs3 = errors;
            if (errors === _errs3) {
              if (data0 && typeof data0 == "object" && !Array.isArray(data0)) {
                let missing1;
                if (
                  (data0.code === undefined && (missing1 = "code")) ||
                  (data0.message === undefined && (missing1 = "message"))
                ) {
                  validate60.errors = [
                    {
                      instancePath: instancePath + "/error",
                      schemaPath: "#/components/schemas/ErrorBody/required",
                      keyword: "required",
                      params: { missingProperty: missing1 },
                      message: "must have required property '" + missing1 + "'",
                    },
                  ];
                  return false;
                } else {
                  const _errs5 = errors;
                  for (const key1 in data0) {
                    if (!(
                      key1 === "code" ||
                      key1 === "details" ||
                      key1 === "message"
                    )) {
                      validate60.errors = [
                        {
                          instancePath: instancePath + "/error",
                          schemaPath:
                            "#/components/schemas/ErrorBody/additionalProperties",
                          keyword: "additionalProperties",
                          params: { additionalProperty: key1 },
                          message: "must NOT have additional properties",
                        },
                      ];
                      return false;
                      break;
                    }
                  }
                  if (_errs5 === errors) {
                    if (data0.code !== undefined) {
                      const _errs6 = errors;
                      if (typeof data0.code !== "string") {
                        validate60.errors = [
                          {
                            instancePath: instancePath + "/error/code",
                            schemaPath:
                              "#/components/schemas/ErrorBody/properties/code/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                      var valid2 = _errs6 === errors;
                    } else {
                      var valid2 = true;
                    }
                    if (valid2) {
                      if (data0.details !== undefined) {
                        let data2 = data0.details;
                        const _errs8 = errors;
                        const _errs9 = errors;
                        let valid3 = false;
                        const _errs10 = errors;
                        if (errors === _errs10) {
                          if (
                            data2 &&
                            typeof data2 == "object" &&
                            !Array.isArray(data2)
                          ) {
                          } else {
                            const err0 = {
                              instancePath: instancePath + "/error/details",
                              schemaPath:
                                "#/components/schemas/ErrorBody/properties/details/anyOf/0/type",
                              keyword: "type",
                              params: { type: "object" },
                              message: "must be object",
                            };
                            if (vErrors === null) {
                              vErrors = [err0];
                            } else {
                              vErrors.push(err0);
                            }
                            errors++;
                          }
                        }
                        var _valid0 = _errs10 === errors;
                        valid3 = valid3 || _valid0;
                        const _errs13 = errors;
                        if (data2 !== null) {
                          const err1 = {
                            instancePath: instancePath + "/error/details",
                            schemaPath:
                              "#/components/schemas/ErrorBody/properties/details/anyOf/1/type",
                            keyword: "type",
                            params: { type: "null" },
                            message: "must be null",
                          };
                          if (vErrors === null) {
                            vErrors = [err1];
                          } else {
                            vErrors.push(err1);
                          }
                          errors++;
                        }
                        var _valid0 = _errs13 === errors;
                        valid3 = valid3 || _valid0;
                        if (!valid3) {
                          const err2 = {
                            instancePath: instancePath + "/error/details",
                            schemaPath:
                              "#/components/schemas/ErrorBody/properties/details/anyOf",
                            keyword: "anyOf",
                            params: {},
                            message: "must match a schema in anyOf",
                          };
                          if (vErrors === null) {
                            vErrors = [err2];
                          } else {
                            vErrors.push(err2);
                          }
                          errors++;
                          validate60.errors = vErrors;
                          return false;
                        } else {
                          errors = _errs9;
                          if (vErrors !== null) {
                            if (_errs9) {
                              vErrors.length = _errs9;
                            } else {
                              vErrors = null;
                            }
                          }
                        }
                        var valid2 = _errs8 === errors;
                      } else {
                        var valid2 = true;
                      }
                      if (valid2) {
                        if (data0.message !== undefined) {
                          const _errs15 = errors;
                          if (typeof data0.message !== "string") {
                            validate60.errors = [
                              {
                                instancePath: instancePath + "/error/message",
                                schemaPath:
                                  "#/components/schemas/ErrorBody/properties/message/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          var valid2 = _errs15 === errors;
                        } else {
                          var valid2 = true;
                        }
                      }
                    }
                  }
                }
              } else {
                validate60.errors = [
                  {
                    instancePath: instancePath + "/error",
                    schemaPath: "#/components/schemas/ErrorBody/type",
                    keyword: "type",
                    params: { type: "object" },
                    message: "must be object",
                  },
                ];
                return false;
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.recoverable !== undefined) {
              const _errs17 = errors;
              if (typeof data.recoverable !== "boolean") {
                validate60.errors = [
                  {
                    instancePath: instancePath + "/recoverable",
                    schemaPath: "#/properties/recoverable/type",
                    keyword: "type",
                    params: { type: "boolean" },
                    message: "must be boolean",
                  },
                ];
                return false;
              }
              var valid0 = _errs17 === errors;
            } else {
              var valid0 = true;
            }
          }
        }
      }
    } else {
      validate60.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate60.errors = vErrors;
  return errors === 0;
}
validate60.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate59(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate59.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate59.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate59.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate59.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              const _errs4 = errors;
              if (
                !validate60(data.payload, {
                  instancePath: instancePath + "/payload",
                  parentData: data,
                  parentDataProperty: "payload",
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate60.errors
                    : vErrors.concat(validate60.errors);
                errors = vErrors.length;
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data2 = data.seq;
                const _errs5 = errors;
                if (!(
                  typeof data2 == "number" &&
                  !(data2 % 1) &&
                  !isNaN(data2)
                )) {
                  validate59.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs5) {
                  if (typeof data2 == "number") {
                    if (data2 < 1 || isNaN(data2)) {
                      validate59.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs5 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs7 = errors;
                  if (errors === _errs7) {
                    if (errors === _errs7) {
                      if (!(typeof data.turn_id === "string")) {
                        validate59.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs7 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data4 = data.type;
                    const _errs9 = errors;
                    if (typeof data4 !== "string") {
                      validate59.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("error" !== data4) {
                      validate59.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "error" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs9 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate59.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate59.errors = vErrors;
  return errors === 0;
}
validate59.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
const schema70 = {
  additionalProperties: false,
  properties: {
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    payload: { $ref: "#/components/schemas/Done" },
    seq: { minimum: 1, title: "Seq", type: "integer" },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
    type: { const: "done", title: "Type", type: "string" },
  },
  required: ["turn_id", "conversation_id", "seq", "type", "payload"],
  title: "DoneEvent",
  type: "object",
};
const schema71 = {
  additionalProperties: false,
  properties: {
    language: {
      anyOf: [{ enum: ["en", "hinglish"], type: "string" }, { type: "null" }],
      default: null,
      title: "Language",
    },
    state: { enum: ["completed", "failed"], title: "State", type: "string" },
  },
  required: ["state"],
  title: "Done",
  type: "object",
};
function validate63(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate63.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.seq === undefined && (missing0 = "seq")) ||
        (data.type === undefined && (missing0 = "type")) ||
        (data.payload === undefined && (missing0 = "payload"))
      ) {
        validate63.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!(
            key0 === "conversation_id" ||
            key0 === "payload" ||
            key0 === "seq" ||
            key0 === "turn_id" ||
            key0 === "type"
          )) {
            validate63.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.conversation_id !== undefined) {
            const _errs2 = errors;
            if (errors === _errs2) {
              if (errors === _errs2) {
                if (!(typeof data.conversation_id === "string")) {
                  validate63.errors = [
                    {
                      instancePath: instancePath + "/conversation_id",
                      schemaPath: "#/properties/conversation_id/type",
                      keyword: "type",
                      params: { type: "string" },
                      message: "must be string",
                    },
                  ];
                  return false;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.payload !== undefined) {
              let data1 = data.payload;
              const _errs4 = errors;
              const _errs5 = errors;
              if (errors === _errs5) {
                if (
                  data1 &&
                  typeof data1 == "object" &&
                  !Array.isArray(data1)
                ) {
                  let missing1;
                  if (data1.state === undefined && (missing1 = "state")) {
                    validate63.errors = [
                      {
                        instancePath: instancePath + "/payload",
                        schemaPath: "#/components/schemas/Done/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      },
                    ];
                    return false;
                  } else {
                    const _errs7 = errors;
                    for (const key1 in data1) {
                      if (!(key1 === "language" || key1 === "state")) {
                        validate63.errors = [
                          {
                            instancePath: instancePath + "/payload",
                            schemaPath:
                              "#/components/schemas/Done/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          },
                        ];
                        return false;
                        break;
                      }
                    }
                    if (_errs7 === errors) {
                      if (data1.language !== undefined) {
                        let data2 = data1.language;
                        const _errs8 = errors;
                        const _errs9 = errors;
                        let valid3 = false;
                        const _errs10 = errors;
                        if (typeof data2 !== "string") {
                          const err0 = {
                            instancePath: instancePath + "/payload/language",
                            schemaPath:
                              "#/components/schemas/Done/properties/language/anyOf/0/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          };
                          if (vErrors === null) {
                            vErrors = [err0];
                          } else {
                            vErrors.push(err0);
                          }
                          errors++;
                        }
                        if (!(data2 === "en" || data2 === "hinglish")) {
                          const err1 = {
                            instancePath: instancePath + "/payload/language",
                            schemaPath:
                              "#/components/schemas/Done/properties/language/anyOf/0/enum",
                            keyword: "enum",
                            params: {
                              allowedValues:
                                schema71.properties.language.anyOf[0].enum,
                            },
                            message:
                              "must be equal to one of the allowed values",
                          };
                          if (vErrors === null) {
                            vErrors = [err1];
                          } else {
                            vErrors.push(err1);
                          }
                          errors++;
                        }
                        var _valid0 = _errs10 === errors;
                        valid3 = valid3 || _valid0;
                        const _errs12 = errors;
                        if (data2 !== null) {
                          const err2 = {
                            instancePath: instancePath + "/payload/language",
                            schemaPath:
                              "#/components/schemas/Done/properties/language/anyOf/1/type",
                            keyword: "type",
                            params: { type: "null" },
                            message: "must be null",
                          };
                          if (vErrors === null) {
                            vErrors = [err2];
                          } else {
                            vErrors.push(err2);
                          }
                          errors++;
                        }
                        var _valid0 = _errs12 === errors;
                        valid3 = valid3 || _valid0;
                        if (!valid3) {
                          const err3 = {
                            instancePath: instancePath + "/payload/language",
                            schemaPath:
                              "#/components/schemas/Done/properties/language/anyOf",
                            keyword: "anyOf",
                            params: {},
                            message: "must match a schema in anyOf",
                          };
                          if (vErrors === null) {
                            vErrors = [err3];
                          } else {
                            vErrors.push(err3);
                          }
                          errors++;
                          validate63.errors = vErrors;
                          return false;
                        } else {
                          errors = _errs9;
                          if (vErrors !== null) {
                            if (_errs9) {
                              vErrors.length = _errs9;
                            } else {
                              vErrors = null;
                            }
                          }
                        }
                        var valid2 = _errs8 === errors;
                      } else {
                        var valid2 = true;
                      }
                      if (valid2) {
                        if (data1.state !== undefined) {
                          let data3 = data1.state;
                          const _errs14 = errors;
                          if (typeof data3 !== "string") {
                            validate63.errors = [
                              {
                                instancePath: instancePath + "/payload/state",
                                schemaPath:
                                  "#/components/schemas/Done/properties/state/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          if (!(data3 === "completed" || data3 === "failed")) {
                            validate63.errors = [
                              {
                                instancePath: instancePath + "/payload/state",
                                schemaPath:
                                  "#/components/schemas/Done/properties/state/enum",
                                keyword: "enum",
                                params: {
                                  allowedValues: schema71.properties.state.enum,
                                },
                                message:
                                  "must be equal to one of the allowed values",
                              },
                            ];
                            return false;
                          }
                          var valid2 = _errs14 === errors;
                        } else {
                          var valid2 = true;
                        }
                      }
                    }
                  }
                } else {
                  validate63.errors = [
                    {
                      instancePath: instancePath + "/payload",
                      schemaPath: "#/components/schemas/Done/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    },
                  ];
                  return false;
                }
              }
              var valid0 = _errs4 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.seq !== undefined) {
                let data4 = data.seq;
                const _errs16 = errors;
                if (!(
                  typeof data4 == "number" &&
                  !(data4 % 1) &&
                  !isNaN(data4)
                )) {
                  validate63.errors = [
                    {
                      instancePath: instancePath + "/seq",
                      schemaPath: "#/properties/seq/type",
                      keyword: "type",
                      params: { type: "integer" },
                      message: "must be integer",
                    },
                  ];
                  return false;
                }
                if (errors === _errs16) {
                  if (typeof data4 == "number") {
                    if (data4 < 1 || isNaN(data4)) {
                      validate63.errors = [
                        {
                          instancePath: instancePath + "/seq",
                          schemaPath: "#/properties/seq/minimum",
                          keyword: "minimum",
                          params: { comparison: ">=", limit: 1 },
                          message: "must be >= 1",
                        },
                      ];
                      return false;
                    }
                  }
                }
                var valid0 = _errs16 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.turn_id !== undefined) {
                  const _errs18 = errors;
                  if (errors === _errs18) {
                    if (errors === _errs18) {
                      if (!(typeof data.turn_id === "string")) {
                        validate63.errors = [
                          {
                            instancePath: instancePath + "/turn_id",
                            schemaPath: "#/properties/turn_id/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                    }
                  }
                  var valid0 = _errs18 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.type !== undefined) {
                    let data6 = data.type;
                    const _errs20 = errors;
                    if (typeof data6 !== "string") {
                      validate63.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/type",
                          keyword: "type",
                          params: { type: "string" },
                          message: "must be string",
                        },
                      ];
                      return false;
                    }
                    if ("done" !== data6) {
                      validate63.errors = [
                        {
                          instancePath: instancePath + "/type",
                          schemaPath: "#/properties/type/const",
                          keyword: "const",
                          params: { allowedValue: "done" },
                          message: "must be equal to constant",
                        },
                      ];
                      return false;
                    }
                    var valid0 = _errs20 === errors;
                  } else {
                    var valid0 = true;
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate63.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate63.errors = vErrors;
  return errors === 0;
}
validate63.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function validate21(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate21.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  const _errs0 = errors;
  let valid0 = false;
  let passing0 = null;
  const _errs1 = errors;
  if (
    !validate22(data, {
      instancePath,
      parentData,
      parentDataProperty,
      rootData,
      dynamicAnchors,
    })
  ) {
    vErrors =
      vErrors === null ? validate22.errors : vErrors.concat(validate22.errors);
    errors = vErrors.length;
  }
  var _valid0 = _errs1 === errors;
  if (_valid0) {
    valid0 = true;
    passing0 = 0;
    var props0 = true;
  }
  const _errs2 = errors;
  if (
    !validate24(data, {
      instancePath,
      parentData,
      parentDataProperty,
      rootData,
      dynamicAnchors,
    })
  ) {
    vErrors =
      vErrors === null ? validate24.errors : vErrors.concat(validate24.errors);
    errors = vErrors.length;
  }
  var _valid0 = _errs2 === errors;
  if (_valid0 && valid0) {
    valid0 = false;
    passing0 = [passing0, 1];
  } else {
    if (_valid0) {
      valid0 = true;
      passing0 = 1;
      if (props0 !== true) {
        props0 = true;
      }
    }
    const _errs3 = errors;
    if (
      !validate26(data, {
        instancePath,
        parentData,
        parentDataProperty,
        rootData,
        dynamicAnchors,
      })
    ) {
      vErrors =
        vErrors === null
          ? validate26.errors
          : vErrors.concat(validate26.errors);
      errors = vErrors.length;
    }
    var _valid0 = _errs3 === errors;
    if (_valid0 && valid0) {
      valid0 = false;
      passing0 = [passing0, 2];
    } else {
      if (_valid0) {
        valid0 = true;
        passing0 = 2;
        if (props0 !== true) {
          props0 = true;
        }
      }
      const _errs4 = errors;
      if (
        !validate28(data, {
          instancePath,
          parentData,
          parentDataProperty,
          rootData,
          dynamicAnchors,
        })
      ) {
        vErrors =
          vErrors === null
            ? validate28.errors
            : vErrors.concat(validate28.errors);
        errors = vErrors.length;
      }
      var _valid0 = _errs4 === errors;
      if (_valid0 && valid0) {
        valid0 = false;
        passing0 = [passing0, 3];
      } else {
        if (_valid0) {
          valid0 = true;
          passing0 = 3;
          if (props0 !== true) {
            props0 = true;
          }
        }
        const _errs5 = errors;
        if (
          !validate38(data, {
            instancePath,
            parentData,
            parentDataProperty,
            rootData,
            dynamicAnchors,
          })
        ) {
          vErrors =
            vErrors === null
              ? validate38.errors
              : vErrors.concat(validate38.errors);
          errors = vErrors.length;
        }
        var _valid0 = _errs5 === errors;
        if (_valid0 && valid0) {
          valid0 = false;
          passing0 = [passing0, 4];
        } else {
          if (_valid0) {
            valid0 = true;
            passing0 = 4;
            if (props0 !== true) {
              props0 = true;
            }
          }
          const _errs6 = errors;
          if (
            !validate46(data, {
              instancePath,
              parentData,
              parentDataProperty,
              rootData,
              dynamicAnchors,
            })
          ) {
            vErrors =
              vErrors === null
                ? validate46.errors
                : vErrors.concat(validate46.errors);
            errors = vErrors.length;
          }
          var _valid0 = _errs6 === errors;
          if (_valid0 && valid0) {
            valid0 = false;
            passing0 = [passing0, 5];
          } else {
            if (_valid0) {
              valid0 = true;
              passing0 = 5;
              if (props0 !== true) {
                props0 = true;
              }
            }
            const _errs7 = errors;
            if (
              !validate51(data, {
                instancePath,
                parentData,
                parentDataProperty,
                rootData,
                dynamicAnchors,
              })
            ) {
              vErrors =
                vErrors === null
                  ? validate51.errors
                  : vErrors.concat(validate51.errors);
              errors = vErrors.length;
            }
            var _valid0 = _errs7 === errors;
            if (_valid0 && valid0) {
              valid0 = false;
              passing0 = [passing0, 6];
            } else {
              if (_valid0) {
                valid0 = true;
                passing0 = 6;
                if (props0 !== true) {
                  props0 = true;
                }
              }
              const _errs8 = errors;
              if (
                !validate57(data, {
                  instancePath,
                  parentData,
                  parentDataProperty,
                  rootData,
                  dynamicAnchors,
                })
              ) {
                vErrors =
                  vErrors === null
                    ? validate57.errors
                    : vErrors.concat(validate57.errors);
                errors = vErrors.length;
              }
              var _valid0 = _errs8 === errors;
              if (_valid0 && valid0) {
                valid0 = false;
                passing0 = [passing0, 7];
              } else {
                if (_valid0) {
                  valid0 = true;
                  passing0 = 7;
                  if (props0 !== true) {
                    props0 = true;
                  }
                }
                const _errs9 = errors;
                if (
                  !validate59(data, {
                    instancePath,
                    parentData,
                    parentDataProperty,
                    rootData,
                    dynamicAnchors,
                  })
                ) {
                  vErrors =
                    vErrors === null
                      ? validate59.errors
                      : vErrors.concat(validate59.errors);
                  errors = vErrors.length;
                }
                var _valid0 = _errs9 === errors;
                if (_valid0 && valid0) {
                  valid0 = false;
                  passing0 = [passing0, 8];
                } else {
                  if (_valid0) {
                    valid0 = true;
                    passing0 = 8;
                    if (props0 !== true) {
                      props0 = true;
                    }
                  }
                  const _errs10 = errors;
                  if (
                    !validate63(data, {
                      instancePath,
                      parentData,
                      parentDataProperty,
                      rootData,
                      dynamicAnchors,
                    })
                  ) {
                    vErrors =
                      vErrors === null
                        ? validate63.errors
                        : vErrors.concat(validate63.errors);
                    errors = vErrors.length;
                  }
                  var _valid0 = _errs10 === errors;
                  if (_valid0 && valid0) {
                    valid0 = false;
                    passing0 = [passing0, 9];
                  } else {
                    if (_valid0) {
                      valid0 = true;
                      passing0 = 9;
                      if (props0 !== true) {
                        props0 = true;
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
  if (!valid0) {
    const err0 = {
      instancePath,
      schemaPath: "#/oneOf",
      keyword: "oneOf",
      params: { passingSchemas: passing0 },
      message: "must match exactly one schema in oneOf",
    };
    if (vErrors === null) {
      vErrors = [err0];
    } else {
      vErrors.push(err0);
    }
    errors++;
    validate21.errors = vErrors;
    return false;
  } else {
    errors = _errs0;
    if (vErrors !== null) {
      if (_errs0) {
        vErrors.length = _errs0;
      } else {
        vErrors = null;
      }
    }
  }
  validate21.errors = vErrors;
  evaluated0.props = props0;
  return errors === 0;
}
validate21.evaluated = { dynamicProps: true, dynamicItems: false };
export const statusValid = validate65;
const schema72 = {
  additionalProperties: false,
  properties: {
    cart: { anyOf: [{ $ref: "#/components/schemas/Cart" }, { type: "null" }] },
    conversation_id: {
      format: "uuid",
      title: "Conversation Id",
      type: "string",
    },
    error: {
      anyOf: [{ $ref: "#/components/schemas/ErrorBody" }, { type: "null" }],
    },
    last_seq: { title: "Last Seq", type: "integer" },
    order: {
      anyOf: [{ $ref: "#/components/schemas/Order" }, { type: "null" }],
    },
    recovery: {
      enum: ["pending", "resolved", "fresh_review_required"],
      title: "Recovery",
      type: "string",
    },
    review: {
      anyOf: [
        { $ref: "#/components/schemas/ReviewRequired" },
        { type: "null" },
      ],
    },
    state: {
      enum: ["pending", "completed", "failed"],
      title: "State",
      type: "string",
    },
    turn_id: { format: "uuid", title: "Turn Id", type: "string" },
  },
  required: [
    "turn_id",
    "conversation_id",
    "state",
    "last_seq",
    "cart",
    "order",
    "review",
    "error",
    "recovery",
  ],
  title: "TurnStatus",
  type: "object",
};
function validate65(
  data,
  {
    instancePath = "",
    parentData,
    parentDataProperty,
    rootData = data,
    dynamicAnchors = {},
  } = {},
) {
  let vErrors = null;
  let errors = 0;
  const evaluated0 = validate65.evaluated;
  if (evaluated0.dynamicProps) {
    evaluated0.props = undefined;
  }
  if (evaluated0.dynamicItems) {
    evaluated0.items = undefined;
  }
  if (errors === 0) {
    if (data && typeof data == "object" && !Array.isArray(data)) {
      let missing0;
      if (
        (data.turn_id === undefined && (missing0 = "turn_id")) ||
        (data.conversation_id === undefined &&
          (missing0 = "conversation_id")) ||
        (data.state === undefined && (missing0 = "state")) ||
        (data.last_seq === undefined && (missing0 = "last_seq")) ||
        (data.cart === undefined && (missing0 = "cart")) ||
        (data.order === undefined && (missing0 = "order")) ||
        (data.review === undefined && (missing0 = "review")) ||
        (data.error === undefined && (missing0 = "error")) ||
        (data.recovery === undefined && (missing0 = "recovery"))
      ) {
        validate65.errors = [
          {
            instancePath,
            schemaPath: "#/required",
            keyword: "required",
            params: { missingProperty: missing0 },
            message: "must have required property '" + missing0 + "'",
          },
        ];
        return false;
      } else {
        const _errs1 = errors;
        for (const key0 in data) {
          if (!func1.call(schema72.properties, key0)) {
            validate65.errors = [
              {
                instancePath,
                schemaPath: "#/additionalProperties",
                keyword: "additionalProperties",
                params: { additionalProperty: key0 },
                message: "must NOT have additional properties",
              },
            ];
            return false;
            break;
          }
        }
        if (_errs1 === errors) {
          if (data.cart !== undefined) {
            let data0 = data.cart;
            const _errs2 = errors;
            const _errs3 = errors;
            let valid1 = false;
            const _errs4 = errors;
            if (
              !validate40(data0, {
                instancePath: instancePath + "/cart",
                parentData: data,
                parentDataProperty: "cart",
                rootData,
                dynamicAnchors,
              })
            ) {
              vErrors =
                vErrors === null
                  ? validate40.errors
                  : vErrors.concat(validate40.errors);
              errors = vErrors.length;
            }
            var _valid0 = _errs4 === errors;
            valid1 = valid1 || _valid0;
            const _errs5 = errors;
            if (data0 !== null) {
              const err0 = {
                instancePath: instancePath + "/cart",
                schemaPath: "#/properties/cart/anyOf/1/type",
                keyword: "type",
                params: { type: "null" },
                message: "must be null",
              };
              if (vErrors === null) {
                vErrors = [err0];
              } else {
                vErrors.push(err0);
              }
              errors++;
            }
            var _valid0 = _errs5 === errors;
            valid1 = valid1 || _valid0;
            if (!valid1) {
              const err1 = {
                instancePath: instancePath + "/cart",
                schemaPath: "#/properties/cart/anyOf",
                keyword: "anyOf",
                params: {},
                message: "must match a schema in anyOf",
              };
              if (vErrors === null) {
                vErrors = [err1];
              } else {
                vErrors.push(err1);
              }
              errors++;
              validate65.errors = vErrors;
              return false;
            } else {
              errors = _errs3;
              if (vErrors !== null) {
                if (_errs3) {
                  vErrors.length = _errs3;
                } else {
                  vErrors = null;
                }
              }
            }
            var valid0 = _errs2 === errors;
          } else {
            var valid0 = true;
          }
          if (valid0) {
            if (data.conversation_id !== undefined) {
              const _errs7 = errors;
              if (errors === _errs7) {
                if (errors === _errs7) {
                  if (!(typeof data.conversation_id === "string")) {
                    validate65.errors = [
                      {
                        instancePath: instancePath + "/conversation_id",
                        schemaPath: "#/properties/conversation_id/type",
                        keyword: "type",
                        params: { type: "string" },
                        message: "must be string",
                      },
                    ];
                    return false;
                  }
                }
              }
              var valid0 = _errs7 === errors;
            } else {
              var valid0 = true;
            }
            if (valid0) {
              if (data.error !== undefined) {
                let data2 = data.error;
                const _errs9 = errors;
                const _errs10 = errors;
                let valid2 = false;
                const _errs11 = errors;
                const _errs12 = errors;
                if (errors === _errs12) {
                  if (
                    data2 &&
                    typeof data2 == "object" &&
                    !Array.isArray(data2)
                  ) {
                    let missing1;
                    if (
                      (data2.code === undefined && (missing1 = "code")) ||
                      (data2.message === undefined && (missing1 = "message"))
                    ) {
                      const err2 = {
                        instancePath: instancePath + "/error",
                        schemaPath: "#/components/schemas/ErrorBody/required",
                        keyword: "required",
                        params: { missingProperty: missing1 },
                        message:
                          "must have required property '" + missing1 + "'",
                      };
                      if (vErrors === null) {
                        vErrors = [err2];
                      } else {
                        vErrors.push(err2);
                      }
                      errors++;
                    } else {
                      const _errs14 = errors;
                      for (const key1 in data2) {
                        if (!(
                          key1 === "code" ||
                          key1 === "details" ||
                          key1 === "message"
                        )) {
                          const err3 = {
                            instancePath: instancePath + "/error",
                            schemaPath:
                              "#/components/schemas/ErrorBody/additionalProperties",
                            keyword: "additionalProperties",
                            params: { additionalProperty: key1 },
                            message: "must NOT have additional properties",
                          };
                          if (vErrors === null) {
                            vErrors = [err3];
                          } else {
                            vErrors.push(err3);
                          }
                          errors++;
                          break;
                        }
                      }
                      if (_errs14 === errors) {
                        if (data2.code !== undefined) {
                          const _errs15 = errors;
                          if (typeof data2.code !== "string") {
                            const err4 = {
                              instancePath: instancePath + "/error/code",
                              schemaPath:
                                "#/components/schemas/ErrorBody/properties/code/type",
                              keyword: "type",
                              params: { type: "string" },
                              message: "must be string",
                            };
                            if (vErrors === null) {
                              vErrors = [err4];
                            } else {
                              vErrors.push(err4);
                            }
                            errors++;
                          }
                          var valid4 = _errs15 === errors;
                        } else {
                          var valid4 = true;
                        }
                        if (valid4) {
                          if (data2.details !== undefined) {
                            let data4 = data2.details;
                            const _errs17 = errors;
                            const _errs18 = errors;
                            let valid5 = false;
                            const _errs19 = errors;
                            if (errors === _errs19) {
                              if (
                                data4 &&
                                typeof data4 == "object" &&
                                !Array.isArray(data4)
                              ) {
                              } else {
                                const err5 = {
                                  instancePath: instancePath + "/error/details",
                                  schemaPath:
                                    "#/components/schemas/ErrorBody/properties/details/anyOf/0/type",
                                  keyword: "type",
                                  params: { type: "object" },
                                  message: "must be object",
                                };
                                if (vErrors === null) {
                                  vErrors = [err5];
                                } else {
                                  vErrors.push(err5);
                                }
                                errors++;
                              }
                            }
                            var _valid2 = _errs19 === errors;
                            valid5 = valid5 || _valid2;
                            const _errs22 = errors;
                            if (data4 !== null) {
                              const err6 = {
                                instancePath: instancePath + "/error/details",
                                schemaPath:
                                  "#/components/schemas/ErrorBody/properties/details/anyOf/1/type",
                                keyword: "type",
                                params: { type: "null" },
                                message: "must be null",
                              };
                              if (vErrors === null) {
                                vErrors = [err6];
                              } else {
                                vErrors.push(err6);
                              }
                              errors++;
                            }
                            var _valid2 = _errs22 === errors;
                            valid5 = valid5 || _valid2;
                            if (!valid5) {
                              const err7 = {
                                instancePath: instancePath + "/error/details",
                                schemaPath:
                                  "#/components/schemas/ErrorBody/properties/details/anyOf",
                                keyword: "anyOf",
                                params: {},
                                message: "must match a schema in anyOf",
                              };
                              if (vErrors === null) {
                                vErrors = [err7];
                              } else {
                                vErrors.push(err7);
                              }
                              errors++;
                            } else {
                              errors = _errs18;
                              if (vErrors !== null) {
                                if (_errs18) {
                                  vErrors.length = _errs18;
                                } else {
                                  vErrors = null;
                                }
                              }
                            }
                            var valid4 = _errs17 === errors;
                          } else {
                            var valid4 = true;
                          }
                          if (valid4) {
                            if (data2.message !== undefined) {
                              const _errs24 = errors;
                              if (typeof data2.message !== "string") {
                                const err8 = {
                                  instancePath: instancePath + "/error/message",
                                  schemaPath:
                                    "#/components/schemas/ErrorBody/properties/message/type",
                                  keyword: "type",
                                  params: { type: "string" },
                                  message: "must be string",
                                };
                                if (vErrors === null) {
                                  vErrors = [err8];
                                } else {
                                  vErrors.push(err8);
                                }
                                errors++;
                              }
                              var valid4 = _errs24 === errors;
                            } else {
                              var valid4 = true;
                            }
                          }
                        }
                      }
                    }
                  } else {
                    const err9 = {
                      instancePath: instancePath + "/error",
                      schemaPath: "#/components/schemas/ErrorBody/type",
                      keyword: "type",
                      params: { type: "object" },
                      message: "must be object",
                    };
                    if (vErrors === null) {
                      vErrors = [err9];
                    } else {
                      vErrors.push(err9);
                    }
                    errors++;
                  }
                }
                var _valid1 = _errs11 === errors;
                valid2 = valid2 || _valid1;
                const _errs26 = errors;
                if (data2 !== null) {
                  const err10 = {
                    instancePath: instancePath + "/error",
                    schemaPath: "#/properties/error/anyOf/1/type",
                    keyword: "type",
                    params: { type: "null" },
                    message: "must be null",
                  };
                  if (vErrors === null) {
                    vErrors = [err10];
                  } else {
                    vErrors.push(err10);
                  }
                  errors++;
                }
                var _valid1 = _errs26 === errors;
                valid2 = valid2 || _valid1;
                if (!valid2) {
                  const err11 = {
                    instancePath: instancePath + "/error",
                    schemaPath: "#/properties/error/anyOf",
                    keyword: "anyOf",
                    params: {},
                    message: "must match a schema in anyOf",
                  };
                  if (vErrors === null) {
                    vErrors = [err11];
                  } else {
                    vErrors.push(err11);
                  }
                  errors++;
                  validate65.errors = vErrors;
                  return false;
                } else {
                  errors = _errs10;
                  if (vErrors !== null) {
                    if (_errs10) {
                      vErrors.length = _errs10;
                    } else {
                      vErrors = null;
                    }
                  }
                }
                var valid0 = _errs9 === errors;
              } else {
                var valid0 = true;
              }
              if (valid0) {
                if (data.last_seq !== undefined) {
                  let data6 = data.last_seq;
                  const _errs28 = errors;
                  if (!(
                    typeof data6 == "number" &&
                    !(data6 % 1) &&
                    !isNaN(data6)
                  )) {
                    validate65.errors = [
                      {
                        instancePath: instancePath + "/last_seq",
                        schemaPath: "#/properties/last_seq/type",
                        keyword: "type",
                        params: { type: "integer" },
                        message: "must be integer",
                      },
                    ];
                    return false;
                  }
                  var valid0 = _errs28 === errors;
                } else {
                  var valid0 = true;
                }
                if (valid0) {
                  if (data.order !== undefined) {
                    let data7 = data.order;
                    const _errs30 = errors;
                    const _errs31 = errors;
                    let valid6 = false;
                    const _errs32 = errors;
                    if (
                      !validate53(data7, {
                        instancePath: instancePath + "/order",
                        parentData: data,
                        parentDataProperty: "order",
                        rootData,
                        dynamicAnchors,
                      })
                    ) {
                      vErrors =
                        vErrors === null
                          ? validate53.errors
                          : vErrors.concat(validate53.errors);
                      errors = vErrors.length;
                    }
                    var _valid3 = _errs32 === errors;
                    valid6 = valid6 || _valid3;
                    const _errs33 = errors;
                    if (data7 !== null) {
                      const err12 = {
                        instancePath: instancePath + "/order",
                        schemaPath: "#/properties/order/anyOf/1/type",
                        keyword: "type",
                        params: { type: "null" },
                        message: "must be null",
                      };
                      if (vErrors === null) {
                        vErrors = [err12];
                      } else {
                        vErrors.push(err12);
                      }
                      errors++;
                    }
                    var _valid3 = _errs33 === errors;
                    valid6 = valid6 || _valid3;
                    if (!valid6) {
                      const err13 = {
                        instancePath: instancePath + "/order",
                        schemaPath: "#/properties/order/anyOf",
                        keyword: "anyOf",
                        params: {},
                        message: "must match a schema in anyOf",
                      };
                      if (vErrors === null) {
                        vErrors = [err13];
                      } else {
                        vErrors.push(err13);
                      }
                      errors++;
                      validate65.errors = vErrors;
                      return false;
                    } else {
                      errors = _errs31;
                      if (vErrors !== null) {
                        if (_errs31) {
                          vErrors.length = _errs31;
                        } else {
                          vErrors = null;
                        }
                      }
                    }
                    var valid0 = _errs30 === errors;
                  } else {
                    var valid0 = true;
                  }
                  if (valid0) {
                    if (data.recovery !== undefined) {
                      let data8 = data.recovery;
                      const _errs35 = errors;
                      if (typeof data8 !== "string") {
                        validate65.errors = [
                          {
                            instancePath: instancePath + "/recovery",
                            schemaPath: "#/properties/recovery/type",
                            keyword: "type",
                            params: { type: "string" },
                            message: "must be string",
                          },
                        ];
                        return false;
                      }
                      if (!(
                        data8 === "pending" ||
                        data8 === "resolved" ||
                        data8 === "fresh_review_required"
                      )) {
                        validate65.errors = [
                          {
                            instancePath: instancePath + "/recovery",
                            schemaPath: "#/properties/recovery/enum",
                            keyword: "enum",
                            params: {
                              allowedValues: schema72.properties.recovery.enum,
                            },
                            message:
                              "must be equal to one of the allowed values",
                          },
                        ];
                        return false;
                      }
                      var valid0 = _errs35 === errors;
                    } else {
                      var valid0 = true;
                    }
                    if (valid0) {
                      if (data.review !== undefined) {
                        let data9 = data.review;
                        const _errs37 = errors;
                        const _errs38 = errors;
                        let valid7 = false;
                        const _errs39 = errors;
                        if (
                          !validate47(data9, {
                            instancePath: instancePath + "/review",
                            parentData: data,
                            parentDataProperty: "review",
                            rootData,
                            dynamicAnchors,
                          })
                        ) {
                          vErrors =
                            vErrors === null
                              ? validate47.errors
                              : vErrors.concat(validate47.errors);
                          errors = vErrors.length;
                        }
                        var _valid4 = _errs39 === errors;
                        valid7 = valid7 || _valid4;
                        const _errs40 = errors;
                        if (data9 !== null) {
                          const err14 = {
                            instancePath: instancePath + "/review",
                            schemaPath: "#/properties/review/anyOf/1/type",
                            keyword: "type",
                            params: { type: "null" },
                            message: "must be null",
                          };
                          if (vErrors === null) {
                            vErrors = [err14];
                          } else {
                            vErrors.push(err14);
                          }
                          errors++;
                        }
                        var _valid4 = _errs40 === errors;
                        valid7 = valid7 || _valid4;
                        if (!valid7) {
                          const err15 = {
                            instancePath: instancePath + "/review",
                            schemaPath: "#/properties/review/anyOf",
                            keyword: "anyOf",
                            params: {},
                            message: "must match a schema in anyOf",
                          };
                          if (vErrors === null) {
                            vErrors = [err15];
                          } else {
                            vErrors.push(err15);
                          }
                          errors++;
                          validate65.errors = vErrors;
                          return false;
                        } else {
                          errors = _errs38;
                          if (vErrors !== null) {
                            if (_errs38) {
                              vErrors.length = _errs38;
                            } else {
                              vErrors = null;
                            }
                          }
                        }
                        var valid0 = _errs37 === errors;
                      } else {
                        var valid0 = true;
                      }
                      if (valid0) {
                        if (data.state !== undefined) {
                          let data10 = data.state;
                          const _errs42 = errors;
                          if (typeof data10 !== "string") {
                            validate65.errors = [
                              {
                                instancePath: instancePath + "/state",
                                schemaPath: "#/properties/state/type",
                                keyword: "type",
                                params: { type: "string" },
                                message: "must be string",
                              },
                            ];
                            return false;
                          }
                          if (!(
                            data10 === "pending" ||
                            data10 === "completed" ||
                            data10 === "failed"
                          )) {
                            validate65.errors = [
                              {
                                instancePath: instancePath + "/state",
                                schemaPath: "#/properties/state/enum",
                                keyword: "enum",
                                params: {
                                  allowedValues: schema72.properties.state.enum,
                                },
                                message:
                                  "must be equal to one of the allowed values",
                              },
                            ];
                            return false;
                          }
                          var valid0 = _errs42 === errors;
                        } else {
                          var valid0 = true;
                        }
                        if (valid0) {
                          if (data.turn_id !== undefined) {
                            const _errs44 = errors;
                            if (errors === _errs44) {
                              if (errors === _errs44) {
                                if (!(typeof data.turn_id === "string")) {
                                  validate65.errors = [
                                    {
                                      instancePath: instancePath + "/turn_id",
                                      schemaPath: "#/properties/turn_id/type",
                                      keyword: "type",
                                      params: { type: "string" },
                                      message: "must be string",
                                    },
                                  ];
                                  return false;
                                }
                              }
                            }
                            var valid0 = _errs44 === errors;
                          } else {
                            var valid0 = true;
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    } else {
      validate65.errors = [
        {
          instancePath,
          schemaPath: "#/type",
          keyword: "type",
          params: { type: "object" },
          message: "must be object",
        },
      ];
      return false;
    }
  }
  validate65.errors = vErrors;
  return errors === 0;
}
validate65.evaluated = {
  props: true,
  dynamicProps: false,
  dynamicItems: false,
};
function ucs2length(s) {
  let n = 0;
  for (let i = 0; i < s.length; n++) {
    const c = s.charCodeAt(i++);
    if (
      c >= 0xd800 &&
      c <= 0xdbff &&
      i < s.length &&
      (s.charCodeAt(i) & 0xfc00) === 0xdc00
    )
      i++;
  }
  return n;
}
