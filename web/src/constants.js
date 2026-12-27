export const ChatEvent = {
  TEXT: "text",
  TOOL_CALL: "tool_call",
  TOOL_RESULT: "tool_result",
  CART: "cart",
  ERROR: "error",
  DONE: "done",
};

export const EntryType = {
  USER: "user",
  TEXT: "text",
  TOOL_CALL: "tool_call",
  DISHES: "dishes",
  ERROR: "error",
};

export const Tool = {
  SEARCH_RESTAURANTS: "search_restaurants",
  GET_MENU: "get_menu",
  ADD_TO_CART: "add_to_cart",
  VIEW_CART: "view_cart",
  PREVIEW_ORDER: "preview_order",
  PLACE_ORDER: "place_order",
  TRACK_ORDER: "track_order",
  CANCEL_ORDER: "cancel_order",
  USER_PROFILE: "user_profile",
};

export const OrderStatus = {
  PLACED: "PLACED",
  ACCEPTED: "ACCEPTED",
  PREPARING: "PREPARING",
  OUT_FOR_DELIVERY: "OUT_FOR_DELIVERY",
  DELIVERED: "DELIVERED",
  CANCELLED: "CANCELLED",
};

export const JOIN_KEY = "join";
export const SHARE_HOURS = 2;
