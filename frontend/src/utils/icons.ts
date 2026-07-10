import type { Component } from "vue";
import {
  BanknotesIcon,
  ChatBubbleLeftRightIcon,
  DocumentTextIcon,
  LifebuoyIcon,
  QuestionMarkCircleIcon,
  ShoppingBagIcon,
} from "@heroicons/vue/24/outline";

import type { Channel } from "@/types/intake";

const channelIcons: Record<Channel, Component> = {
  text: DocumentTextIcon,
  voice: ChatBubbleLeftRightIcon,
};

const requestTypeIcons: Record<string, Component> = {
  billing: BanknotesIcon,
  support: LifebuoyIcon,
  sales: ShoppingBagIcon,
  general: DocumentTextIcon,
  unknown: QuestionMarkCircleIcon,
};

export function channelIcon(channel: Channel): Component {
  return channelIcons[channel];
}

export function requestTypeIcon(requestType: string): Component {
  return requestTypeIcons[requestType] ?? QuestionMarkCircleIcon;
}
