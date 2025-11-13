FROM alpine:latest

RUN apk add --no-cache curl bash

COPY generator.sh /generator.sh
RUN chmod +x /generator.sh

# Create log directory
RUN mkdir -p /var/log/nginx

CMD ["/generator.sh"]
