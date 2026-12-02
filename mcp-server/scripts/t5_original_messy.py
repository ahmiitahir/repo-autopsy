def process_order(order, user, inventory, config):
    total = 0
    messages = []
    if order is None:
        return None
    if order.get("items"):
        for item in order["items"]:
            if item["sku"] in inventory:
                if inventory[item["sku"]] >= item["qty"]:
                    price = item["price"] * item["qty"]
                    if user.get("tier") == "gold":
                        price = price * 0.85
                    elif user.get("tier") == "silver":
                        price = price * 0.92
                    elif user.get("tier") == "bronze":
                        price = price * 0.97
                    if item.get("category") == "electronics":
                        if config.get("electronics_tax"):
                            price = price * (1 + config["electronics_tax"])
                    elif item.get("category") == "food":
                        if config.get("food_tax"):
                            price = price * (1 + config["food_tax"])
                    else:
                        if config.get("general_tax"):
                            price = price * (1 + config["general_tax"])
                    total += price
                    inventory[item["sku"]] -= item["qty"]
                else:
                    if config.get("allow_backorder"):
                        messages.append("backordered " + item["sku"])
                        total += item["price"] * item["qty"] * 0.5
                    else:
                        messages.append("insufficient stock for " + item["sku"])
            else:
                messages.append("unknown sku " + item["sku"])
    if order.get("coupon"):
        if order["coupon"] == "SAVE10":
            total = total - 10 if total > 10 else 0
        elif order["coupon"] == "HALF" and user.get("tier") == "gold":
            total = total / 2
        elif order["coupon"] == "FREESHIP":
            messages.append("free shipping")
    if total > 1000:
        if user.get("verified"):
            messages.append("large order approved")
        else:
            messages.append("verification required")
            return {"status": "hold", "total": total, "messages": messages}
    if config.get("round"):
        total = round(total, 2)
    return {"status": "ok", "total": total, "messages": messages}
